#!/usr/bin/env python3
"""変換器が別の計算に置き換える整数演算の .wast を作り、spec.py で走らせる。引数はそのまま spec.py に渡す。

初回用の変換器は、定数での割り算を逆数の掛け算に置き換える。割る数ごとに桁数や式が変わるので、
境目になる割る数と割られる数の組み合わせを、Python の整数で計算した答えと比べる。
C を経る版も含めて、128 ビットの積を求める補助関数の呼び出しは、その場の乗算に置き換える。
"""
import pathlib, random, subprocess, sys, tempfile

random.seed(1)
SHAPES = {
    # 式の値をそのまま返す。
    "plain": "local.get 0 {t}.const {v} {op}",
    # 割られる数のローカルへ書き戻す。
    "local": "local.get 0 {t}.const {v} {op} local.set 0 local.get 0",
    # 割られる数を後でも使う。
    "kept": "local.get 0 {t}.const {v} {op} local.get 0 {t}.xor local.get 0 {t}.xor",
    # 計算の途中の値がレジスタをふさいでいる。
    "busy": " ".join("local.get 0 {t}.const %d {t}.mul" % k for k in range(3, 15))
            + " local.get 0 {t}.const 1 {t}.add {t}.const 1 {t}.sub {t}.const {v} {op} local.set 1"
            + " {t}.add" * 11 + " local.get 0 {t}.const %d {t}.mul {t}.sub local.get 1 {t}.add" % sum(range(3, 15)),
}


def cases(bits):
    top = 1 << bits
    near = {k + d for e in range(bits) for k in [1 << e] for d in (-1, 0, 1)}
    small = set(range(1, 30)) | {60, 100, 125, 255, 641, 1000, 3600, 10000, 86400, 139968, 1000000007, 6700417}
    divisors = {v % top for k in near | small for v in (k, -k)} - {0}
    divisors |= {random.getrandbits(random.randint(2, bits)) | 1 for _ in range(40)}
    return sorted(divisors)


def dividends(bits, v, signed):
    top = 1 << bits
    size = min(v, top - v) if signed else v
    limit = top // 2 if signed else top
    last = (limit - 1) // size * size
    some = {0, 1, size - 1, size, size + 1, last - 1, last, last + 1, limit - 1, limit, random.getrandbits(bits),
            random.randrange(limit // size + 1) * size}
    if signed:
        some |= {-x for x in some}
    return sorted({x % top for x in some})


def answer(bits, op, x, v):
    if op.endswith("_u"):
        return x // v if op.startswith("div") else x % v
    x, v = (k - (1 << bits) if k >> (bits - 1) else k for k in (x, v))
    q = abs(x) // abs(v) * (1 if (x < 0) == (v < 0) else -1)
    return q if op.startswith("div") else x - q * v


def division(bits, op):
    """割る数と式の形ごとに関数を 1 つ作る。データに並べた割られる数と答えを順に調べ、最初に違った番地を返す。"""
    t, size = f"i{bits}", bits // 8
    body, checks, data = [], [], b""
    for v in cases(bits):
        for shape in ("plain", random.choice(["local", "kept", "busy"])):
            start = len(data)
            for x in dividends(bits, v, op.endswith("_s")):
                if op == "div_s" and v == (1 << bits) - 1 and x == 1 << (bits - 1):
                    continue
                data += x.to_bytes(size, "little") + (answer(bits, op, x, v) % (1 << bits)).to_bytes(size, "little")
            name = f"{shape}_{v}"
            body.append(f"""(func $f{len(body)} (param {t}) (result {t}) (local {t})
  {SHAPES[shape].format(t=t, v=v, op=f"{t}.{op}")})
(func (export "{name}") (result i32) (local i32)
  i32.const {start} local.set 0
  loop
    local.get 0 {t}.load call $f{len(body)}
    local.get 0 {t}.load offset={size} {t}.ne if local.get 0 return end
    local.get 0 i32.const {size * 2} i32.add local.tee 0 i32.const {len(data)} i32.lt_u br_if 0
  end
  i32.const -1)""")
            checks.append(f'(assert_return (invoke "{name}") (i32.const -1))')
    text = "".join(f"\\{b:02x}" for b in data)
    return "\n".join(["(module", f'(memory {len(data) // 65536 + 1})(data (i32.const 0) "{text}")', *body, ")", *checks])


# compiler-rt の __multi3。変換器はこの形の関数を見つけて、呼び出しを置き換える。
PRODUCT = """(func $product (param i32 i64 i64 i64 i64) (local i64)
  local.get 0 local.get 4 local.get 1 i64.mul local.get 2 local.get 3 i64.mul i64.add local.get 3 i64.const 32
  i64.shr_u local.tee 2 local.get 1 i64.const 32 i64.shr_u local.tee 4 i64.mul i64.add local.get 3
  i64.const 4294967295 i64.and local.tee 3 local.get 1 i64.const 4294967295 i64.and local.tee 1 i64.mul local.tee 5
  i64.const 32 i64.shr_u local.get 3 local.get 4 i64.mul i64.add local.tee 3 i64.const 32 i64.shr_u i64.add
  local.get 3 i64.const 4294967295 i64.and local.get 2 local.get 1 i64.mul i64.add local.tee 1 i64.const 32
  i64.shr_u i64.add i64.store offset=8 local.get 0 local.get 1 i64.const 32 i64.shl local.get 5
  i64.const 4294967295 i64.and i64.or i64.store)"""
# 補助関数の呼び方。a と b の上位の語は、0 のときと、そうでないときがある。
CALLS = {
    "plain": "i32.const 32 local.get 0 {ah} local.get 1 {bh} call $product",
    # 書き込み先を計算で求め、途中の値と、読み終えていないローカルを残したまま呼ぶ。
    "busy": " ".join("local.get 0 i64.const %d i64.mul" % k for k in range(3, 15))
            + " local.get 2 i32.const 16 i32.add local.get 0 i64.const 1 i64.add i64.const 1 i64.sub {ah}"
              " local.get 1 {bh} call $product" + " i64.add" * 11 + " local.get 0 i64.const %d i64.mul i64.ne"
              " if unreachable end" % sum(range(3, 15)),
    # 同じ値どうしの積ではなく、直前の答えを次の積に使う。
    "chained": "i32.const 32 local.get 0 {ah} i64.const 1 i64.const 0 call $product"
               " local.get 2 i32.const 16 i32.add i32.const 32 i64.load {ah} local.get 1 {bh} call $product",
}
HIGHS = {"0": ("i64.const 0", 0), "1": ("i64.const 1", 1), "x": ("local.get 1", None)}


def product():
    """答えの下位と上位の語を、別々の関数で返す。"""
    body, checks = [], []
    words = [0, 1, 3, 0xffffffff, 1 << 32, (1 << 63) - 1, 1 << 63, (1 << 64) - 1] + [random.getrandbits(64) for _ in range(6)]
    for shape, text in CALLS.items():
        for h, (ah, high_a) in HIGHS.items():
            for k, (bh, high_b) in HIGHS.items():
                for half in (0, 8):
                    name = f"{shape}_{h}{k}_{half}"
                    body.append(f'(func (export "{name}") (param i64 i64) (result i64) (local i32) i32.const 16 local.set 2 '
                                + text.format(ah=ah, bh=bh) + f" i32.const 32 i64.load offset={half})")
                    for a in words:
                        for b in random.sample(words, 4):
                            x = a + ((b if high_a is None else high_a) << 64)
                            y = b + ((b if high_b is None else high_b) << 64)
                            checks.append(f'(assert_return (invoke "{name}" (i64.const {a}) (i64.const {b})) '
                                          f"(i64.const {x * y >> half * 8 & (1 << 64) - 1}))")
    # 書き込み先がメモリの外なら停止する。
    body.append('(func (export "outside") i32.const 65528 i64.const 2 i64.const 0 i64.const 3 i64.const 0 call $product)')
    checks.append('(assert_trap (invoke "outside") "out of bounds memory access")')
    # 本体が同じでも、引数が 1 つ少なく、代わりのローカルが 0 のままの関数は、積の関数として扱わない。
    head = "$product (param i32 i64 i64 i64 i64) (local i64)"
    assert head in PRODUCT
    body.append(PRODUCT.replace(head, "$short (param i32 i64 i64 i64) (local i64 i64)"))
    for half in (0, 8):
        body.append(f'(func (export "short_{half}") (param i64 i64) (result i64) i32.const 32 local.get 0 i64.const 5 local.get 1 '
                    f"call $short i32.const 32 i64.load offset={half})")
        for a, b in zip(words, reversed(words)):
            checks.append(f'(assert_return (invoke "short_{half}" (i64.const {a}) (i64.const {b})) '
                          f"(i64.const {(a + (5 << 64)) * b >> half * 8 & (1 << 64) - 1}))")
    # 積の関数かどうかは、その本体を検証する前に調べる。番号が正しくなくても、検証の誤りとして報告する。
    for wrong in ("(i64.store (local.get 0) (local.get 99))", "(local.set 99 (local.get 1))", "(local.set 0 (local.get 1))", "(i64.mul)"):
        checks.append('(assert_invalid (module (memory 1) (func (call 1 (i32.const 0) (i64.const 1) (i64.const 2) (i64.const 3) (i64.const 4)))'
                      f'(func (param i32 i64 i64 i64 i64) {wrong})) "")')
    # メモリのないモジュールの、積と同じ形の関数も同じ。
    checks.append('(assert_invalid (module (func (call $product (i32.const 0) (i64.const 1) (i64.const 2) (i64.const 3) (i64.const 4)))'
                  f'{PRODUCT}) "unknown memory")')
    return "\n".join(["(module (memory 1)", PRODUCT, *body, ")", *checks])


with tempfile.TemporaryDirectory() as d:
    paths = [pathlib.Path(d) / "product.wast"]
    paths[0].write_text(product())
    for bits in (32, 64):
        for op in ("div_s", "div_u", "rem_s", "rem_u"):
            paths.append(pathlib.Path(d) / f"i{bits}_{op}.wast")
            paths[-1].write_text(division(bits, op))
    sys.exit(subprocess.run([sys.executable, pathlib.Path(__file__).with_name("spec.py"), *sys.argv[1:], *paths]).returncode)

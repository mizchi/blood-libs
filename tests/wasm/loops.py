#!/usr/bin/env python3
"""ローカルの多い入れ子のループを乱数で作り、spec.py で走らせる。引数はそのまま spec.py に渡す。

初回用の変換器は、呼び出しのないループの間だけ、よく読むローカルをレジスタに載せ替える。
ループの抜け方（条件つき、表引き、途中の return、最後まで回る）によらず値が合うことを、同じ計算を Python で行って確かめる。

もう読まれないローカルは、呼び出しの前後で退避せず、最後に読む命令がそのレジスタを上書きする。半分のモジュールでは、
最後の答えに一部のローカルだけを使い、途中で読まれなくなる値を増やす。読まれるかどうかの集合が 1 語で足りない場合と、
調べる数の上限を超える場合も通るように、使わないローカルを間に挟む。
"""
import pathlib, random, subprocess, sys, tempfile

INTS, FLOATS, VECTORS = 14, 4, 2
MASK = (1 << 64) - 1
OPS = {"i64.add": lambda a, b: a + b, "i64.sub": lambda a, b: a - b, "i64.mul": lambda a, b: a * b, "i64.xor": lambda a, b: a ^ b,
       "i64.and": lambda a, b: a & b, "i64.or": lambda a, b: a | b, "i64.shl": lambda a, b: a << (b & 63),
       "i64.shr_u": lambda a, b: a >> (b & 63), "i64.lt_u": lambda a, b: a < b, "i64.eq": lambda a, b: a == b}


class Leave(Exception):
    """depth 段外のブロックの終わりへ飛ぶ。"""
    def __init__(self, depth): self.depth = depth


class Return(Exception):
    pass


class Maker:
    """文を作り、WAT の行と、Python で実行する関数の組にする。値は、整数は 64 ビットの符号なし、小数は小さい整数に限る。"""
    def __init__(self, seed, short):
        self.r = random.Random(seed)
        self.counters = 0
        # 文で使う整数のローカル。短い関数では絞り、同じものを何度も読ませる。
        self.pool = self.r.sample(range(INTS), 3) if short else range(INTS)

    def expression(self, depth):
        r = self.r
        if depth == 0 or r.random() < 0.2:
            if r.random() < 0.25:
                v = r.choice([0, 1, 3, 0xffffffff, MASK, r.getrandbits(64)])
                return f"i64.const {v}", lambda s: v
            i = r.choice(self.pool)
            return f"local.get $i{i}", lambda s: s.i[i]
        if r.random() < 0.1:
            text, value = self.expression(depth - 1)
            i = r.choice(self.pool)

            def tee(s):
                s.i[i] = value(s)
                return s.i[i]
            return f"{text} local.tee $i{i}", tee
        op = r.choice([*OPS])
        (a, x), (b, y) = self.expression(depth - 1), self.expression(depth - 1)
        wide = " i64.extend_i32_u" if op in ("i64.lt_u", "i64.eq") else ""

        def run(s):
            left = x(s)
            return int(OPS[op](left, y(s))) & MASK
        return f"{a} {b} {op}{wide}", run

    def statement(self, nest, calls, loops):
        """nest は囲んでいるブロックの数。いちばん外は関数の本体を包むブロック。calls なら関数も呼ぶ。"""
        r = self.r
        kind = r.random()
        if kind < 0.45:
            text, value = self.expression(3)
            i = r.choice(self.pool)
            return f"{text} local.set $i{i}", lambda s: s.i.__setitem__(i, value(s))
        if kind < 0.55:
            a, b, c = (r.randrange(FLOATS) for _ in range(3))
            k = r.randrange(1, 9)

            def floats(s):
                s.f[c] = float((int(s.f[a]) + int(s.f[b]) + k) % 1024)
            return (f"local.get $f{a} local.get $f{b} f64.add f64.const {k} f64.add i64.trunc_f64_u i64.const 1023 i64.and "
                    f"f64.convert_i64_u local.set $f{c}"), floats
        if kind < 0.62:
            a, b, i = r.randrange(VECTORS), r.randrange(VECTORS), r.choice(self.pool)

            def vectors(s):
                s.v[a] = [(x + s.i[i]) & MASK for x in s.v[b]]
            return f"local.get $v{b} local.get $i{i} i64x2.splat i64x2.add local.set $v{a}", vectors
        if kind < 0.72:
            # 条件つきで、どこか外側のブロックの終わりへ抜ける。
            text, value = self.expression(2)
            depth = r.randrange(nest)

            def leave(s):
                if value(s) & 7 == 0: raise Leave(depth)
            return f"{text} i64.const 7 i64.and i64.eqz br_if {depth}", leave
        if kind < 0.76:
            text, value = self.expression(2)
            depths = [r.randrange(nest) for _ in range(3)]

            def table(s):
                k = value(s) & 15
                if k < 3: raise Leave(depths[k])
            return (f"block {text} i64.const 15 i64.and i32.wrap_i64 local.tee $t i32.const 3 i32.ge_u br_if 0 "
                    f"local.get $t br_table {' '.join(str(d + 1) for d in depths)} {depths[0] + 1} end"), table
        if kind < 0.78:
            text, value = self.expression(2)

            def quit(s):
                if value(s) & 31 == 5: raise Return
            return f"{text} i64.const 31 i64.and i64.const 5 i64.eq if call $sum return end", quit
        if kind < 0.84 and calls:
            i, k = r.choice(self.pool), r.choice(self.pool)
            return (f"local.get $i{i} call $clobber local.set $i{k}",
                    lambda s: s.i.__setitem__(k, (s.i[i] * 31 + 7) & MASK))
        if loops:
            return self.loop(nest, calls and r.random() < 0.3, loops - 1)
        text, run = self.block(nest + 1, calls, 0, 2)
        if r.random() < 0.5: return f"block {text} end", self.scope(run)
        # 片方だけの if と、両方ある if。
        when, value = self.expression(2)
        other, instead = self.block(nest + 1, calls, 0, r.randrange(3))
        both = self.scope(lambda s: (run if value(s) & 3 else instead)(s))
        return f"{when} i32.wrap_i64 i32.const 3 i32.and if {text} {'else ' + other if other else ''} end", both

    @staticmethod
    def scope(run):
        """外側のブロックの終わりへ飛ぶとき、1 段抜ける。"""
        def inside(s):
            try: run(s)
            except Leave as e:
                if e.depth: raise Leave(e.depth - 1)
        return inside

    def block(self, nest, calls, loops, n):
        parts = [self.statement(nest, calls, loops) for _ in range(n)]

        def run(s):
            for _, step in parts: step(s)
        return "\n".join(t for t, _ in parts), run

    def loop(self, nest, calls, loops):
        """block と loop の組。中から見て、0 はもう一度回り、1 は抜ける。"""
        return self.repeated(self.r.randrange(1, 7), self.block(nest + 2, calls, loops, self.r.randrange(2, 7)))

    def tower(self, nest, levels):
        """levels 段の入れ子。どの段にも、内側のループの前と後に文がある。回数が掛け合わさるので、2 度回るのは 4 段に 1 段。"""
        if levels == 0: return self.block(nest, False, 0, 3)
        (a, before), (b, inside), (c, after) = self.block(nest + 2, False, 0, 1), self.tower(nest + 2, levels - 1), self.block(nest + 2, False, 0, 1)

        def run(s): before(s); inside(s); after(s)
        return self.repeated(2 if levels % 4 == 0 else 1, (f"{a}\n{b}\n{c}", run))

    def repeated(self, turns, body):
        (text, run), n = body, self.counters
        self.counters += 1

        def repeat(s):
            k = 0
            while True:
                k += 1
                if k > turns: return
                try: run(s)
                except Leave as e:
                    if e.depth == 0: continue
                    if e.depth == 1: return
                    raise Leave(e.depth - 2)
        return (f"i32.const 0 local.set $c{n} block loop local.get $c{n} i32.const 1 i32.add local.tee $c{n} "
                f"i32.const {turns} i32.gt_u br_if 1\n{text}\nbr 0 end end"), repeat


class State:
    def __init__(self, x):
        self.i = [(x * (k + 1) + k) & MASK for k in range(INTS)]
        self.f = [float(k + 1) for k in range(FLOATS)]
        self.v = [[k, k + 5] for k in range(VECTORS)]

    def sum(self, used):
        out = 0
        for k, x in enumerate([*self.i, *map(int, self.f), *(x for v in self.v for x in v)]):
            if k in used: out = (out * 1000003 ^ x) & MASK
        return out


def module(seed, short):
    m = Maker(seed, short)
    calls = m.r.random() < 0.7
    # 12 個に 1 つは、呼び出しのない深い入れ子にする。
    text, run = m.block(1, calls, 1, m.r.randrange(2, 6)) if short else m.block(1, calls, 3, 6) if seed % 12 else m.tower(1, 24)
    # 呼び出しの重みを大きくし、壊れるレジスタをローカルに割り当てさせない。空いたレジスタが、ループごとの載せ替えに使われる。
    heavy = "block loop loop loop " + "i64.const 1 call $clobber drop " * 12 + "br 3 end end end end\n" if calls else ""
    names = [f"$i{k}" for k in range(INTS)]
    parts = [*(f"local.get {n}" for n in names), *(f"local.get $f{k} i64.trunc_f64_u" for k in range(FLOATS)),
             *(f"local.get $v{k} i64x2.extract_lane {lane}" for k in range(VECTORS) for lane in (0, 1))]
    # 答えに使うローカル。
    used = {m.r.choice(m.pool)} if short else {*range(len(parts))} if seed % 2 else {*m.r.sample(range(len(parts)), m.r.randrange(1, 6))}
    total = "i64.const 0 " + "".join(f"i64.const 1000003 i64.mul {x} i64.xor " for k, x in enumerate(parts) if k in used)
    # 答えの計算はどこから抜けても同じなので、$sum はその場に展開する。
    text = text.replace("call $sum", total)
    start = " ".join(f"local.get $x i64.const {k + 1} i64.mul i64.const {k} i64.add local.set $i{k}" for k in range(INTS))
    start += " ".join([""] + [f"f64.const {k + 1} local.set $f{k}" for k in range(FLOATS)]
                      + [f"v128.const i64x2 {k} {k + 5} local.set $v{k}" for k in range(VECTORS)])
    # 呼び出しで壊れてよいレジスタを、実際に壊す。
    clobber = ("(func $clobber (param $a i64) (result i64) (local $b i64) (local $c i64) (local $d i64) (local $e f64)\n"
               "local.get $a i64.const 31 i64.mul local.set $b local.get $a i64.const 5 i64.xor local.tee $c local.get $b i64.add local.set $d\n"
               "f64.const 9 f64.sqrt local.tee $e i64.trunc_f64_u local.get $d i64.add local.get $c i64.sub local.get $b i64.sub i64.const 4 i64.add local.get $b i64.add)")
    # 使わないローカルを挟む。
    unused = "(local" + " i32" * m.r.choice([40, 100, 1015]) + ")" if seed % 5 == 2 else ""
    declared = " ".join([*(f"(local {n} i64)" for n in names[:7]), unused, *(f"(local {n} i64)" for n in names[7:]), *(f"(local $f{k} f64)" for k in range(FLOATS)),
                         *(f"(local $v{k} v128)" for k in range(VECTORS)), "(local $t i32)",
                         *(f"(local $c{k} i32)" for k in range(m.counters))])
    out = [f'(module {clobber}\n(func (export "run") (param $x i64) (result i64) {declared}\n{start}\n{heavy}block\n{text}\nend\n{total}))']
    for x in [0, 1, 2, 77, 1 << 63, MASK, m.r.getrandbits(64), m.r.getrandbits(64)][-3 if short else 0:]:
        s = State(x)
        try: run(s)
        except (Leave, Return): pass
        out.append(f'(assert_return (invoke "run" (i64.const {x})) (i64.const {s.sum(used)}))')
    return "\n".join(out)


with tempfile.TemporaryDirectory() as d:
    paths = []
    for part in range(4):
        paths.append(pathlib.Path(d) / f"loops{part}.wast")
        # 大きい関数と、値がすぐに読まれなくなる短い関数。
        paths[-1].write_text("\n".join([*(module(part * 1000 + k, False) for k in range(60)), *(module(part * 1000 + k, True) for k in range(300))]))
    sys.exit(subprocess.run([sys.executable, pathlib.Path(__file__).with_name("spec.py"), *sys.argv[1:], *paths]).returncode)

#!/usr/bin/env python3
"""小数の演算の結果を幅の違う整数のレーンとして読んだ値と、レーンごとの回転を確かめる。引数はそのまま spec.py に渡す。

Clang 18 は、小数として負にならない値の符号の知識を、幅の違うレーンにも当てはめてしまうことがある。
回転は、シフト 2 つを合わせる並びを 1 命令にまとめるところを確かめる。まとめてはいけない、似た並びも混ぜる。
正しい答えは Python で求める。
"""
import math, pathlib, random, struct, subprocess, sys, tempfile

random.seed(1)
MASK = (1 << 128) - 1


def lanes(x, bits, signed=False):
    out = [x >> i & (1 << bits) - 1 for i in range(0, 128, bits)]
    return [v - (1 << bits) if signed and v >> bits - 1 else v for v in out]


def join(values, bits):
    return sum((v & (1 << bits) - 1) << i * bits for i, v in enumerate(values))


def floats(x, bits): return list(struct.unpack("<4f" if bits == 32 else "<2d", x.to_bytes(16, "little")))
def pack(values, bits): return int.from_bytes(struct.pack("<4f" if bits == 32 else "<2d", *values), "little")


def each(bits, f): return lambda x: pack([f(v) for v in floats(x, bits)], bits)


# 小数の演算。どれも、入力は有限の小さい値か整数に限る。
MAKERS = {
    "f32x4.convert_i32x4_u": (lambda x: pack([float(v) for v in lanes(x, 32)], 32), 0),
    "f32x4.convert_i32x4_s": (lambda x: pack([float(v) for v in lanes(x, 32, True)], 32), 0),
    "f64x2.convert_low_i32x4_u": (lambda x: pack([float(v) for v in lanes(x, 32)[:2]], 64), 0),
    "f64x2.convert_low_i32x4_s": (lambda x: pack([float(v) for v in lanes(x, 32, True)[:2]], 64), 0),
    "f32x4.demote_f64x2_zero": (lambda x: pack([*floats(x, 64), 0.0, 0.0], 32), 64),
    "f64x2.promote_low_f32x4": (lambda x: pack(floats(x, 32)[:2], 64), 32),
}
for t, bits in (("f32x4", 32), ("f64x2", 64)):
    MAKERS |= {
        f"{t}.abs": (each(bits, abs), bits),
        f"{t}.neg": (each(bits, lambda v: -v), bits),
        f"{t}.abs {t}.neg": (each(bits, lambda v: -abs(v)), bits),
        f"{t}.abs {t}.sqrt": (each(bits, lambda v: math.sqrt(abs(v))), bits),
        f"{t}.floor": (each(bits, lambda v: math.copysign(math.floor(v), v)), bits),
        f"local.get 0 {t}.mul": (each(bits, lambda v: v * v), bits),
        f"{t}.abs local.get 0 {t}.abs {t}.add": (each(bits, lambda v: abs(v) + abs(v)), bits),
        f"{t}.abs v128.const {t} {'1 ' * (128 // bits)} {t}.max": (each(bits, lambda v: max(abs(v), 1.0)), bits),
        f"{t}.abs v128.const {t} {'1 ' * (128 // bits)} {t}.pmin": (each(bits, lambda v: min(abs(v), 1.0)), bits),
    }
single = lambda v: struct.unpack("<f", struct.pack("<f", v))[0]
MAKERS |= {
    # 負にも NaN にもならないと分かる、ほかの作り方。
    "f32x4.convert_i32x4_u f32x4.sqrt": (lambda x: pack([math.sqrt(single(float(v))) for v in lanes(x, 32)], 32), 0),
    "f64x2.convert_low_i32x4_u f64x2.sqrt": (lambda x: pack([math.sqrt(v) for v in lanes(x, 32)[:2]], 64), 0),
    "f32x4.convert_i32x4_u local.get 0 f32x4.convert_i32x4_u f32x4.add": (lambda x: pack([2 * single(float(v)) for v in lanes(x, 32)], 32), 0),
    "f32x4.convert_i32x4_s local.get 0 f32x4.convert_i32x4_s f32x4.mul": (lambda x: pack([single(float(v)) ** 2 for v in lanes(x, 32, True)], 32), 0),
    "f64x2.convert_low_i32x4_s local.get 0 f64x2.convert_low_i32x4_s f64x2.mul": (lambda x: pack([float(v) ** 2 for v in lanes(x, 32, True)[:2]], 64), 0),
    "i32x4.extract_lane 0 f32.convert_i32_u f32x4.splat": (lambda x: pack([float(lanes(x, 32)[0])] * 4, 32), 0),
    "i32x4.extract_lane 0 f64.convert_i32_u f64x2.splat": (lambda x: pack([float(lanes(x, 32)[0])] * 2, 64), 0),
    "i64x2.extract_lane 0 f64.convert_i64_u f64x2.splat": (lambda x: pack([float(lanes(x, 64)[0])] * 2, 64), 0),
    "i32x4.extract_lane 0 f32.convert_i32_u f32.sqrt f32x4.splat": (lambda x: pack([math.sqrt(single(float(lanes(x, 32)[0])))] * 4, 32), 0),
}
ZERO = "v128.const i64x2 0 0"
READERS = {}
for name, bits in (("i8x16", 8), ("i16x8", 16), ("i32x4", 32), ("i64x2", 64)):
    READERS |= {
        f"{name}.bitmask i64.extend_i32_u i64x2.splat": lambda x, b=bits: sum(join([v < 0], 1) << i for i, v in enumerate(lanes(x, b, True))) * ((1 << 64) + 1),
        f"i32.const {bits - 1} {name}.shr_s": lambda x, b=bits: join([v >> b - 1 for v in lanes(x, b, True)], b),
        f"{ZERO} {name}.lt_s": lambda x, b=bits: join([-(v < 0) for v in lanes(x, b, True)], b),
        f"{name}.abs": lambda x, b=bits: join([abs(v) for v in lanes(x, b, True)], b),
    }
    if bits < 64:
        wide = {"i8x16": "i16x8", "i16x8": "i32x4", "i32x4": "i64x2"}[name]
        READERS |= {
            f"{ZERO} {name}.max_s": lambda x, b=bits: join([max(v, 0) for v in lanes(x, b, True)], b),
            f"{wide}.extend_low_{name}_s": lambda x, b=bits: join(lanes(x, b, True)[:64 // b], b * 2),
            f"{wide}.extend_high_{name}_s": lambda x, b=bits: join(lanes(x, b, True)[64 // b:], b * 2),
        }
    if bits in (16, 32):
        low = {"i16x8": "i8x16", "i32x4": "i16x8"}[name]
        clamp = lambda v, b: max(-(1 << b - 1), min((1 << b - 1) - 1, v))
        READERS[f"{ZERO} {low}.narrow_{name}_s"] = lambda x, b=bits: join([clamp(v, b // 2) for v in lanes(x, b, True)], b // 2)


def inputs(kind):
    if not kind: return [random.getrandbits(128) for _ in range(4)] + [join([0xd4d4d4d4] * 4, 32), join([0x80000000, 1, 0xffffffff, 0], 32)]
    n = 128 // kind
    return [pack([random.uniform(-1e4, 1e4) for _ in range(n)], kind) for _ in range(5)] + [pack([-1.0, 0.1] * (n // 2), kind)]


body, checks = [], []
for i, (maker, (make, kind)) in enumerate(MAKERS.items()):
    values = inputs(kind)
    for j, (reader, read) in enumerate(READERS.items()):
        body.append(f'(func (export "f{i}_{j}") (param v128) (result v128) local.get 0 {maker} {reader})')
        for x in values:
            lo, hi = lanes(read(make(x)) & MASK, 64)
            a, b = lanes(x, 64)
            checks.append(f'(assert_return (invoke "f{i}_{j}" (v128.const i64x2 {a} {b})) (v128.const i64x2 {lo} {hi})) ;; {maker} | {reader}')


def shifts(x, y, bits, left, right):
    """x を左へ、y を右へずらして合わせる。"""
    return join([(a << left % bits | b >> right % bits) for a, b in zip(lanes(x, bits), lanes(y, bits))], bits)


for name, bits in (("i32x4", 32), ("i64x2", 64)):
    for k in range(bits + 1):
        for miss in (0, 1) if k in (0, 7, 8, bits - 1) else (0,):
            shl, shr = f"i32.const {k} {name}.shl", f"i32.const {bits - k + miss} {name}.shr_u"
            turn = lambda x, k=k, m=bits - k + miss, b=bits: shifts(x, x, b, k, m)
            for j, (code, f) in enumerate({
                f"local.get 0 {shl} local.get 0 {shr} v128.or": lambda x, y: turn(x),
                f"local.get 0 {shr} local.get 0 {shl} v128.xor": lambda x, y: turn(x) if (k % bits and not miss) else join([a >> (bits - k + miss) % bits ^ a << k % bits for a in lanes(x, bits)], bits),
                # 回した後でも、元の値がそのまま読めるか。
                f"local.get 0 local.get 1 v128.xor local.tee 2 {shl} local.get 2 {shr} v128.or local.get 2 i32x4.add": lambda x, y: join([a + b for a, b in zip(lanes(turn(x ^ y), 32), lanes(x ^ y, 32))], 32),
                f"local.get 1 local.get 0 {shl} local.get 0 {shr} v128.or local.set 0 local.get 0 i32x4.sub": lambda x, y: join([a - b for a, b in zip(lanes(y, 32), lanes(turn(x), 32))], 32),
                # 別の値を合わせるので、回転ではない。
                f"local.get 0 {shl} local.get 1 {shr} v128.or": lambda x, y: shifts(x, y, bits, k, bits - k + miss),
            }.items()):
                export = f"r{bits}_{k}_{miss}_{j}"
                body.append(f'(func (export "{export}") (param v128 v128) (result v128) (local v128) {code})')
                for _ in range(2):
                    x, y = random.getrandbits(128), random.getrandbits(128)
                    args = " ".join("(v128.const i64x2 {} {})".format(*lanes(v, 64)) for v in (x, y))
                    checks.append(f'(assert_return (invoke "{export}" {args}) (v128.const i64x2 {" ".join(map(str, lanes(f(x, y), 64)))})) ;; {code}')
with tempfile.TemporaryDirectory() as d:
    path = pathlib.Path(d) / "lanes.wast"
    path.write_text("\n".join(["(module", *body, ")", *checks]))
    sys.exit(subprocess.run([sys.executable, pathlib.Path(__file__).with_name("spec.py"), *sys.argv[1:], path]).returncode)

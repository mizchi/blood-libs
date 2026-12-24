"""画像・音声・文書・そのほかのファイル形式"""
import struct

from cases import mutated, octets, rng, string


def _damaged(data, spare=()):
    """切るか、1 バイトを変える。spare の位置は変えない。"""
    data = [*data]
    if rng.random() < .3:
        return data[:rng.randrange(len(data) + 1)]
    data[rng.choice([i for i in range(len(data)) if i not in spare])] = rng.randrange(256)
    return data


def y4m():
    for _ in range(3000):
        w, h, color = rng.randrange(1, 6), rng.randrange(1, 6), rng.choice(("mono", "mono12", "420", "420p10", "420p12", "420jpeg", "420paldv", "420mpeg2", "422", "422p10", "422p12", "444", "444p10", "444p12"))
        fields = [f"W{w}", f"H{h}", f"F{rng.randrange(99)}:{rng.randrange(9)}", *rng.sample(("A1:1", "A128:117", "Xabc", "XYSCSS=420", "X"), rng.randrange(3))]
        # 本物は C を最後に書くので、X もそれに合わせた順に置く。
        if color != "420" or rng.random() < .5:
            fields.append("C" + color)
        if rng.random() < .2:
            fields[rng.randrange(len(fields))] = rng.choice(("W0", "Wx", "H", "F3", "F3:x", "Cxyz", "C420p", "A1", "W99999999", "", "C420p11"))
        size = 1 if color in ("mono", "420", "422", "444", "420jpeg", "420paldv", "420mpeg2") else 2
        chroma = {"m": 0, "0": (w + 1) // 2 * ((h + 1) // 2), "2": (w + 1) // 2 * h, "4": w * h}["m" if color[0] == "m" else color[2]]
        data = ("YUV4MPEG2 " + " ".join(fields) + "\n").encode()
        for _ in range(rng.randrange(4)):
            data += rng.choice((b"FRAME\n", b"FRAME\n", b"FRAME Ixyz\n")) + rng.randbytes(size * (w * h + 2 * chroma))
        # 見出しの未知の項目を、本物は X で始まるものしか書き戻せない。1 バイトの誤りはフレームの側だけに入れる。
        at = data.index(b"\n")
        yield {"op": "y4m", "p": _damaged(data, range(at)) if rng.random() < .3 else [*data]}


def _chunk(name, body):
    return name + struct.pack("<I", len(body)) + body


def wav():
    guid = bytes((0, 0, 0, 0, 16, 0, 128, 0, 0, 170, 0, 56, 155, 113))
    for _ in range(4000):
        channels, rate, size = rng.choice((1, 1, 2, 3, 6)), rng.choice((8000, 44100, 96000)), rng.choice((1, 2, 3, 4))
        kind = 3 if size == 4 and rng.random() < .5 else 1
        wide = rng.random() < .5
        # 4 バイトに 24 ビットを入れたものは、本物が下側から読むので混ぜない。
        head = struct.pack("<HHIIHH", 0xfffe if wide else kind, channels, rate, rate * channels * size + (rng.random() < .03), channels * size, 8 * size)
        if wide:
            head += struct.pack("<HHIH", 22, rng.choice((0, 8 * size)), 3, kind) + (guid if rng.random() < .95 else bytes(14))
        elif size < 4 and kind == 1 and rng.random() < .3:
            head += bytes(2)
        body = rng.randbytes(channels * size * 2 * rng.randrange(5) + (rng.random() < .05))
        # 本物は fact の長さを見ずに 4 バイトだけ読み、奇数長のチャンクの詰め物も飛ばさない。
        broken = rng.random() < .3
        extra = [_chunk(b"LIST", bytes(rng.randrange(4) * 2)), b"" if broken else _chunk(b"fact", bytes(4)), b""]
        data = b"RIFF" + bytes(4) + b"WAVE" + rng.choice(extra) + _chunk(b"fmt ", head) + rng.choice(extra) + _chunk(b"data", body)
        # 本物は fmt の余りを読み飛ばさず、データのないファイルではおかしなビット数を見逃す。
        at = data.index(b"fmt ")
        yield {"op": "wav", "p": _damaged(data, [at + i for i in (4, 5, 6, 7, 22, 23, 26, 27)]) if broken else [*data]}
        bits = rng.choice((8, 16, 24, 32, 32, 12))
        middle, width = 1 << 31, 1 << rng.choice((bits, bits, bits, 9)) - 1
        xs = [middle + rng.randrange(-width, width) for _ in range(channels * 2 * rng.randrange(5) + (channels > 1 and rng.random() < .1))]
        yield {"op": "wav.write", "a": "f" if bits == 32 and rng.random() < .5 else "i", "ys": [rate, channels, bits], "xs": [x % (1 << 32) for x in xs]}


def _ogg_sum(data):
    r = 0
    for b in data:
        r ^= b << 24
        for _ in range(8):
            r = (r << 1 ^ (0x04c11db7 if r >> 31 else 0)) & 0xffffffff
    return r


def _ogg_page(flags, position, stream, number, lacing, body):
    head = b"OggS" + struct.pack("<BBQIII", 0, flags, position, stream, number, 0) + bytes([len(lacing), *lacing])
    return head[:22] + struct.pack("<I", _ogg_sum(head + body)) + head[26:] + body


def ogg():
    for _ in range(1500):
        data, waits, begun = b"", {}, set()
        for number in range(rng.randrange(1, 7)):
            stream = rng.randrange(3)
            lacing = [rng.choice((255, 0, 7, 254)) if rng.random() < .3 else rng.randrange(5) for _ in range(rng.randrange(6))]
            flags = waits.get(stream, 0) | (0 if stream in begun else 2) | rng.choice((0, 0, 4))
            if rng.random() < .04:
                flags ^= rng.choice((1, 2))
            page = _ogg_page(flags, rng.randrange(1 << 64), stream, number, lacing, rng.randbytes(sum(lacing)))
            begun.add(stream)
            waits[stream] = int(lacing[-1] == 255) if lacing else waits.get(stream, 0)
            data += rng.choice((b"", b"", b"", b"junk OgOggO")) + page
        yield {"op": "ogg", "p": _damaged(data) if rng.random() < .3 else [*data]}
        packets = [[rng.randrange(3), rng.choice((0, 5, 254, 255, 256, 510, rng.randrange(2000), 70000 if rng.random() < .02 else 1)), rng.randrange(1 << 64), rng.choice((0, 0, 0, 1))] for _ in range(rng.randrange(12))]
        packets += [[s, 3, 9, 2] for s in {p[0] for p in packets}]
        yield {"op": "ogg.write", "xs": sum(packets, [])}

"""画像・音声・文書・そのほかのファイル形式"""
import re
import struct
from pathlib import Path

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


CVSS_METRICS = {
    "": (6, "AV:L,A,N AC:H,M,L Au:M,S,N C:N,P,C I:N,P,C A:N,P,C E:U,POC,F,H,ND RL:OF,TF,W,U,ND RC:UC,UR,C,ND CDP:N,L,LM,MH,H,ND TD:N,L,M,H,ND CR:L,M,H,ND IR:L,M,H,ND AR:L,M,H,ND"),
    "CVSS:3.0/": (8, "AV:N,A,L,P AC:L,H PR:N,L,H UI:N,R S:U,C C:H,L,N I:H,L,N A:H,L,N E:X,H,F,P,U RL:X,U,W,T,O RC:X,C,R,U CR:X,H,M,L IR:X,H,M,L AR:X,H,M,L "
                     "MAV:X,N,A,L,P MAC:X,L,H MPR:X,N,L,H MUI:X,N,R MS:X,U,C MC:X,H,L,N MI:X,H,L,N MA:X,H,L,N"),
    "CVSS:4.0/": (11, "AV:N,A,L,P AC:L,H AT:N,P PR:N,L,H UI:N,P,A VC:H,L,N VI:H,L,N VA:H,L,N SC:H,L,N SI:H,L,N SA:H,L,N E:X,A,P,U CR:X,H,M,L IR:X,H,M,L AR:X,H,M,L "
                      "MAV:X,N,A,L,P MAC:X,L,H MAT:X,N,P MPR:X,N,L,H MUI:X,N,P,A MVC:X,H,L,N MVI:X,H,L,N MVA:X,H,L,N MSC:X,H,L,N MSI:X,S,H,L,N MSA:X,S,H,L,N "
                      "S:X,N,P AU:X,N,Y R:X,A,U,I V:X,D,C RE:X,L,M,H U:X,Clear,Green,Amber,Red"),
}


def cvss():
    kinds = {k: (n, [(m.split(":")[0], m.split(":")[1].split(",")) for m in text.split()]) for k, (n, text) in CVSS_METRICS.items()}
    kinds["CVSS:3.1/"] = kinds["CVSS:3.0/"]
    for _ in range(12000):
        head = rng.choice([*kinds])
        needed, metrics = kinds[head]
        some = rng.choice((0, 0, .2, .6))
        parts = [f"{m}:{rng.choice(values)}" for i, (m, values) in enumerate(metrics) if i < needed or rng.random() < some]
        if rng.random() < .2:
            rng.shuffle(parts)
        if rng.random() < .1:
            parts[rng.randrange(len(parts))] = rng.choice(("", "AV", "AV:", "AV:N", "E:X:X", "ZZ:N", "C:Q", ":", "MAV:S"))
        yield {"op": "cvss", "a": rng.choice((head,) * 30 + ("CVSS:3.2/", "CVSS:3/", "")) + "/".join(parts), "ss": rng.sample([m for m, _ in metrics], 5)}


def _spdx_names(kind):
    """crates/spdx_data.blood に書き出した、本物の一覧。"""
    text = (Path(__file__).parents[3] / "crates/spdx_data.blood").read_text()
    if kind == "exceptions":
        return re.findall(r'^    "(.+)",$', text, re.M)
    return re.findall(r'^    \("([^"]+)"', text, re.M)


def spdx():
    names, exceptions = _spdx_names("licenses"), _spdx_names("exceptions")
    # 本物は LPPL の比較で WITH を見ず、"gnu gpl v2" を GPL-3.0 と読む。"-with-" の付く廃止名には、ありえない "-only" を付ける。どれも本物の誤り。
    plain = [n for n in names if not n.startswith("LPPL") and not n.endswith("+")]
    lasting = [n for n in plain if "-with-" not in n]
    loose = "apache 2.0,Apache2,APACHE,asl2.0,bsd 2-clause,BSD3,bsd,cc0,gnu gpl v3,GPL v2,gpl v3,GPLv2,gplv3,GPL3,gpl2,gpl,LGPL,AGPLv3,agpl,mpl2,MPL,simplified bsd license,zlib,mit".split(",")
    families = [[n for n in plain if n.startswith(p)] for p in ("GPL-", "LGPL-", "Apache-", "MPL-", "CC-BY-", "OLDAP-", "AFL-", "EUPL-", "BSD-", "Python-")]
    common = ["MIT", "Apache-2.0", "BSD-3-Clause", "ISC", "GPL-3.0-only", "GPL-2.0-or-later", "MPL-2.0"]

    def lic(lax, pick):
        x = rng.random()
        if lax and x < .4:
            return rng.choice(loose)
        if x < .1:
            return rng.choice(("LicenseRef-a", "LicenseRef-b.1", "DocumentRef-x:LicenseRef-a", "DocumentRef-spdx-tool-1.2:LicenseRef-MIT"))
        return rng.choice(rng.choice((common, lasting if lax else plain, pick)))

    def term(lax, pick):
        x, y = lic(lax, pick), rng.random()
        plus = "+" if y < .15 and "Ref-" not in x and not (lax and x.endswith("later")) else ""
        w = " WITH " + rng.choice(exceptions + ["AdditionRef-z", "DocumentRef-q:AdditionRef-z"] * 9) if rng.random() < .15 else ""
        return x + plus + w

    def expr(lax, pick, depth=0):
        if depth > 3 or rng.random() < .35:
            return term(lax, pick)
        ops = (" AND ", " OR ", " and ", " or ") + (("/", " / ") if lax else ())
        s = "".join(expr(lax, pick, depth + 1) + rng.choice(ops) for _ in range(rng.randrange(1, 4))) + term(lax, pick)
        return f"({s})" if rng.random() < .5 else s

    pieces = ["(", ")", "+", " ", " AND ", " OR ", " WITH ", "MIT", "GPL-2.0", "LLVM-exception", "LicenseRef-", ":", "/", "é", "_", "DocumentRef-a:", "\t", ""]
    for _ in range(5000):
        lax = rng.random() < .4
        s = expr(lax, rng.choice(families[2:]))
        # 緩い読み方では、名前の途中で切れたときの読み方が本物と違う。
        if rng.random() < .3 and not lax:
            i = rng.randrange(len(s) + 1)
            s = s[:i] + rng.choice(pieces) + s[i + rng.randrange(3):]
            # 本物は "LicenseRef-" の後が空でも受け入れるが、規格では 1 文字以上要る。
            s = re.sub(r"Ref-(?![\w.-])|Ref-(?=[é_])", "Ref-0", s)
            # 2 つ目の ":" は、本物では語の終わりになるので、誤りの位置がずれる。
            if re.search(r":[\w.-]*:", s):
                continue
        yield {"op": "spdx", "a": rng.choice((s,) * 60 + ("", " ", "()", "AND")), "n": int(lax)}
    for _ in range(3000):
        pick = rng.choice(families)
        yield {"op": "spdx.decide", "a": expr(False, pick), "ss": [term(False, pick).replace("+", "") for _ in range(rng.randrange(1, 5))]}
    # "GPL-2.0+" も廃止された名前として一覧にあるが、本物は末尾の "+" を落としてから探す。
    for n in [n for n in names if not n.endswith("+")] + ["", "MIT-", "Z", "0", "ISC2"]:
        yield {"op": "spdx.license", "a": n}


def _mmdb_value(v, known, width):
    """値を 1 つ書く。known にある値は、位置を指すだけにする。width は指し示しの長さ。"""
    key = repr(v)
    if known is not None and key in known and rng.random() < .8:
        to, w = known[key], width if width else rng.choice((1, 2, 3, 4))
        bias = (0, 2048, 526336, 0)[w - 1]
        if w == 4:
            return bytes([1 << 5 | 3 << 3]) + to.to_bytes(4, "big")
        if bias <= to < bias + (1 << 8 * w + 3):
            to -= bias
            return bytes([1 << 5 | w - 1 << 3 | to >> 8 * w]) + (to & (1 << 8 * w) - 1).to_bytes(w, "big")

    def head(kind, size):
        first, rest = (size, b"") if size < 29 else (29, bytes([size - 29])) if size < 285 else (30, (size - 285).to_bytes(2, "big"))
        return bytes([kind << 5 | first]) + rest if kind < 8 else bytes([first, kind - 7]) + rest

    def whole(kind, n):
        b = n.to_bytes((n.bit_length() + 7) // 8, "big")
        return head(kind, len(b)) + b
    kind, x = v
    if kind == "map":
        return head(7, len(x)) + b"".join(_mmdb_value(("text", k), known, width) + _mmdb_value(y, known, width) for k, y in x)
    if kind == "array":
        return head(11, len(x)) + b"".join(_mmdb_value(y, known, width) for y in x)
    if kind in ("text", "bytes"):
        b = x.encode() if kind == "text" else bytes(x)
        return head(2 if kind == "text" else 4, len(b)) + b
    if kind == "bool":
        return head(14, int(x))
    if kind == "double":
        return head(3, 8) + struct.pack(">d", x)
    if kind == "float":
        return head(15, 4) + struct.pack(">f", x)
    if kind == "int":
        return head(8, 4) + struct.pack(">i", x) if x < 0 or rng.random() < .5 else whole(8, x)
    return whole({"u16": 5, "u32": 6, "u64": 9, "u128": 10}[kind], x)


def _mmdb_random(depth=0):
    kind = rng.choice(("text", "text", "u16", "u32", "u64", "u128", "int", "bool", "double", "float", "bytes") + ("map", "array") * (2 if depth < 4 else 0))
    if kind in ("map", "array"):
        items = [_mmdb_random(depth + 1) for _ in range(rng.randrange(5))]
        return kind, [(k, x) for k, x in zip(("country", "iso_code", "names", "en", "location"), items)] if kind == "map" else items
    if kind in ("text", "bytes"):
        n = rng.choice((0, 3, 8, 28, 29, 40, 284, 285, 300))
        return kind, "".join(rng.choice("abcé東") for _ in range(n)) if kind == "text" else [rng.randrange(256) for _ in range(n)]
    if kind == "bool":
        return kind, rng.random() < .5
    if kind in ("double", "float"):
        return kind, rng.choice((0, 1.5, -37.25, 1e10))
    if kind == "int":
        return kind, rng.choice((0, 1, -1, -2**31, 2**31 - 1, rng.randrange(-1000, 1000)))
    return kind, rng.getrandbits(rng.randrange(1 + {"u16": 16, "u32": 32, "u64": 64, "u128": 128}[kind]))


def maxminddb():
    marker = b"\xab\xcd\xefMaxMind.com"

    def address(six):
        if six:
            words = [rng.choice((0, 0, 1, 0x2001, 0x2002, 0xffff, rng.randrange(65536))) for _ in range(8)]
            return ":".join(f"{w:x}" for w in words)
        return ".".join(str(rng.choice((0, 1, 10, 128, 255, rng.randrange(256)))) for _ in range(4))
    for _ in range(3000):
        six, bits = rng.random() < .6, rng.choice((24, 28, 32))
        total = 128 if six else 32
        # 木を [左, 右] の入れ子で作り、IPv6 では IPv4 の部分を ::/96 に置く。
        tree, networks = [None, None], []
        for _ in range(rng.randrange(1, 9)):
            four = six and rng.random() < .6
            n = rng.randrange(1, 33 if four or not six else 129)
            path = [0] * 96 * four + [rng.randrange(2) if rng.random() < .5 or i > 8 else 0 for i in range(n)]
            networks.append(path)
        values = [_mmdb_random() if rng.random() < .5 else ("map", [("country", ("map", [("iso_code", ("text", rng.choice(("JP", "FR", "US"))))]))]) for _ in range(3)]
        for path in networks:
            at = tree
            for b in path[:-1]:
                if not isinstance(at[b], list):
                    at[b] = [at[b], at[b]]
                at = at[b]
            at[path[-1]] = rng.randrange(3)
        nodes, alias = [], None
        if six and rng.random() < .5:
            # ::ffff:0:0/96 と 2002::/16 からも、IPv4 の木へつなぐ。
            four = tree
            for _ in range(96):
                four = four[0] if isinstance(four, list) else None
            if isinstance(four, list):
                for path in ([0] * 80 + [1] * 16, [int(b) for b in f"{0x2002:016b}"]):
                    at = tree
                    for b in path[:-1]:
                        if not isinstance(at[b], list):
                            at[b] = [at[b], at[b]]
                        at = at[b]
                    at[path[-1]] = four
        seen = {}

        def number(t):
            if id(t) not in seen:
                seen[id(t)] = len(nodes)
                nodes.append(t)
                for x in t:
                    if isinstance(x, list):
                        number(x)
        number(tree)
        section, places, known = b"", [], {}
        for v in values:
            for part in (("text", "country"), ("text", "iso_code"), v):
                if rng.random() < .8 or part is v:
                    known_here = dict(known)
                    known.setdefault(repr(part), len(section))
                    if part is v:
                        places.append(len(section))
                    section += _mmdb_value(part, known_here, 0)
        if rng.random() < .1:
            section = bytes(3000) + section
            places = [p + 3000 for p in places]
            section = section if rng.random() < .3 else section[:3000] + b"".join(_mmdb_value(v, None, 0) for v in values)

        def record(x):
            return len(nodes) if x is None else seen[id(x)] if isinstance(x, list) else len(nodes) + 16 + places[x]
        out = b""
        for t in nodes:
            a, b = record(t[0]), record(t[1])
            if bits == 28:
                out += (a & 0xffffff).to_bytes(3, "big") + bytes([a >> 24 << 4 | b >> 24]) + (b & 0xffffff).to_bytes(3, "big")
            else:
                out += a.to_bytes(bits // 8, "big") + b.to_bytes(bits // 8, "big")
        body = out + bytes(16) + section
        if rng.random() < .3:
            body = bytes(_damaged(body))
        fields = [("binary_format_major_version", ("u16", 2)), ("binary_format_minor_version", ("u16", 0)), ("build_epoch", ("u64", 1700000000)),
                  ("database_type", ("text", "Test-City")), ("description", ("map", [("en", ("text", "a test"))])), ("ip_version", ("u16", 6 if six else 4)),
                  ("languages", ("array", [("text", "en")])), ("node_count", ("u32", len(nodes))), ("record_size", ("u16", bits))]
        if rng.random() < .1:
            i = rng.choice((0, 5, 7, 8))
            fields[i] = (fields[i][0], (fields[i][1][0], rng.choice((0, 1, 3, 5, 26, 4000))))
        elif rng.random() < .05:
            del fields[rng.choice((0, 5, 7, 8))]
        head = marker if rng.random() < .97 else marker[1:]
        around = [".".join(str(int("".join(map(str, p))[-32:].ljust(32, "0")[i:i + 8], 2)) for i in (0, 8, 16, 24)) for p in networks[:2] if len(p) in range(33) or len(p) > 96]
        where = rng.random() < .3
        yield {"op": "maxminddb", "p": [*(body + head + _mmdb_value(("map", fields), None, 0))], "ss": [address(rng.random() < .3) for _ in range(3)] + around,
               "a": address(six and rng.random() < .5) if where else "", "n": rng.randrange(33) if where else 0}

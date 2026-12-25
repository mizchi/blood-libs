"""画像・音声・文書・そのほかのファイル形式"""
import base64
import json
import re
import struct
import zlib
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
    """pkgs/spdx/spdx_data.blood に書き出した、本物の一覧。"""
    text = (Path(__file__).parents[3] / "pkgs/spdx/spdx_data.blood").read_text()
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


def terminfo():
    text = (Path(__file__).parents[3] / "pkgs/terminfo/terminfo_data.blood").read_text()
    names = [re.findall(r'"(.+?)"', part) for part in text.split("priv const")[1:]]
    # 本物は、termcap から来た短い名前を知らない。
    known = [[n for n in part if not re.match("OT|meml|memu|box1", n)] for part in names]
    for _ in range(2500):
        wide, w = (True, "<i") if rng.random() < .5 else (False, "<h")
        title = rng.choice(("xterm-256color|xterm with 256 colors", "xterm", "vt100|vt100-am|dec vt100 (w/advanced video)", "a|b|c|d e"))
        flags = [int(rng.random() < .4) for _ in range(rng.randrange(45))]
        numbers = [rng.choice((-1, -1, 80, 8, 32767, rng.randrange(65536) if wide else 5)) for _ in range(rng.randrange(40))]

        def strings(count):
            table, offsets = b"", []
            for _ in range(count):
                if rng.random() < .5:
                    offsets.append(rng.choice((-1, -1, -2)))
                else:
                    offsets.append(len(table))
                    table += bytes(rng.choice(b"\x1b[%p1d;Hmxyz") for _ in range(rng.randrange(8))) + b"\0"
            return table, offsets
        table, offsets = strings(rng.choice((0, 5, 40, 414, 420)))
        head = title.encode() + b"\0"
        data = bytes((0x1e, 2) if wide else (0x1a, 1)) + struct.pack("<5h", len(head), len(flags), len(numbers), len(offsets), len(table)) + head + bytes(flags)
        data += bytes(len(data) % 2) + b"".join(struct.pack(w, n) for n in numbers) + b"".join(struct.pack("<h", o) for o in offsets) + table
        if rng.random() < .3:
            # 本物は、取り消された旗(254)を誤りとし、個数が合わずに残りが出ても黙って捨てる。
            data = bytes(_damaged(data, [*range(2, 12), *range(12 + len(head), 12 + len(head) + len(flags))]))
            if rng.random() < .1:
                data = data[:4] + struct.pack("<h", -5) + data[6:]
        elif rng.random() < .6:
            data += bytes(len(data) % 2)
            more, numbers2 = [int(rng.random() < .7) for _ in range(rng.randrange(4))], [rng.randrange(300) for _ in range(rng.randrange(3))]
            table, offsets = strings(rng.randrange(5))
            extra, at = [b"AX\0", b"XT\0", b"U8\0", b"RGB\0", b"Smulx\0", b"kDC5\0", b"E3\0", b"Cs\0", b"Ss\0", b"Tc\0"], 0
            extra = rng.sample(extra, len(more) + len(numbers2) + len(offsets))
            places = [sum(map(len, extra[:i])) for i in range(len(extra))]
            table += b"".join(extra)
            data += struct.pack("<5h", len(more), len(numbers2), len(offsets), len(offsets) + len(extra), len(table)) + bytes(more) + bytes(len(more) % 2)
            data += b"".join(struct.pack(w, n) for n in numbers2) + b"".join(struct.pack("<h", o) for o in offsets + places) + table
        yield {"op": "terminfo", "p": [*data], "ss": rng.sample(sum(known, []), 60) + known[2][:20] + ["AX", "XT", "U8", "RGB", "Smulx", "kDC5", "E3", "Cs", "Ss", "Tc"]}

    real = ["\x1b[%i%p1%d;%p2%dH", "\x1b[%?%p1%{8}%<%t3%p1%d%e%p1%{16}%<%t9%p1%{8}%-%d%e38;5;%p1%d%;m", "%p1%s%l%d", "\x1b]4;%p1%d;rgb:%p2%{255}%*%{1000}%/%02X\x1b\\",
            "%?%p9%t\x1b(0%e\x1b(B%;\x1b[0%?%p6%t;1%;%?%p2%t;4%;m", "%p1%'c'%+%c", "%p1%Pa%ga%gb%+%d", "%p1%PA%gA%d", "\x1bP%p1%d%%%p2%:+d", "%p1%#x%p2%#X"]
    safe = ["%p1", "%p2", "%p3", "%d", "%02d", "%03d", "%x", "%X", "%o", "%:+d", "%c", "%{5}", "%{0}", "%'a'", "%+", "%-", "%*", "%/", "%m", "%&", "%|",
            "%^", "%~", "%=", "%<", "%>", "%A", "%O", "%i", "%Pa", "%ga", "%PZ", "%gZ", "%%", "ab", ";", "%s", "%.2s", "%l"]
    for _ in range(4000):
        s = rng.choice(real)
        if rng.random() < .7:
            s = "".join(rng.choice(safe) for _ in range(rng.randrange(1, 12)))
            if rng.random() < .4:
                s += f"%?%p1%t{rng.choice(safe)}%e%p2{rng.choice(safe)}%;{rng.choice(safe)}"
        # 本物は "%i" を 1 度しか数えない。知らない命令や途中で切れた命令では、無限に回り続ける。
        if s.count("%i") > 1 or rng.random() < .05:
            s = rng.choice(("%t", "%;", "%e", "%p1%?%t", "%p1%?%e", "%?%p4%tabc", "%?%p1%t%;%;"))
        # 本物は整数の ".n" を無視し、条件が文字列でも真とする。0 に "#" を付けたとき、本物は printf と違って "0x0" とする。負の数の桁をそろえるときも、符号の前に 0 を置く。
        number = rng.randrange(1, 127)
        yield {"op": "terminfo.expand", "p": [*s.encode()], "xs": [x + 2**31 for x in (number, rng.randrange(1, 100), rng.randrange(1, 5), 0, 1, 0, 1, 1, 0)], "b": "" if "%t" in s else rng.choice(("", "", "text", "é"))}


def iso8601():
    def date():
        dash, year = rng.choice(("-", "")), rng.choice(("0000", "1900", "2000", "2023", "2024", "9999", f"{rng.randrange(1600, 2300)}", "+002024", "-000001", "+275760", "-000000"))
        return f"{year}{dash}{rng.choice((1, 2, 2, 6, 10, 12, rng.randrange(14))):02}{dash}{rng.choice((1, 28, 29, 30, 31, rng.randrange(33))):02}"

    def clock(digits=12):
        colon = rng.choice((":", ":", ""))
        s = f"{rng.choice((0, 10, 23, rng.randrange(25))):02}{colon}{rng.randrange(61):02}"
        if rng.random() < .7:
            s += f"{colon}{rng.choice((0, 59, 60, rng.randrange(62))):02}"
            if rng.random() < .5:
                s += rng.choice(".,") + "".join(rng.choice("0123456789") for _ in range(rng.randrange(1, digits + 1)))
        return s

    def offset():
        return rng.choice(("Z", "z", "+00:00", "-00:00", "+09:00", "-0330", "+05", "+01:02:03", "-010203", "+24:00", "", ""))

    keys = "[u-ca=hebrew]", "[u-ca=islamic-civil]", "[!u-ca=hebrew]", "[!u-ca=iso8601]", "[foo=bar]", "[_x-1=a-b2]", "[!foo=bar]", "[x=]", "[X=y]", "[x=a--b]", "[x=-a]", "[1x=a]"
    zones = "[Asia/Tokyo]", "[!Europe/Paris]", "[UTC]", "[+09:00]", "[!-0330]", "[+05]", "[+01:02:03]", "[Etc/GMT+5]", "[America/Argentina/Buenos_Aires]", "[a//b]", "[/a]", "[]", "[.a]", "[Asia]"
    for _ in range(6000):
        s = date()
        if rng.random() < .8:
            s += rng.choice("TTTt x") + clock() + offset()
        if rng.random() < .5:
            s += rng.choice((*zones, ""))
        s += "".join(rng.choice(keys[:6] if rng.random() < .8 else keys) for _ in range(rng.choice((0, 0, 1, 2, 3))))
        yield {"op": "ixdtf", "a": mutated(s, "0123456789-+:TZ[]!=/a.é") if rng.random() < .2 else s}
        s = rng.choice(("T", "", "t")) + clock() + offset()
        yield {"op": "iso8601.time", "a": mutated(s, "0123456789-+:TZ.") if rng.random() < .2 else s}

    for _ in range(3000):
        year, dash = rng.choice((1900, 2000, 2015, 2020, 2023, 2024, 2026, rng.randrange(10000))), rng.choice(("-", ""))
        # 本物は区切りの有無を混ぜてもよく、秒の後でなくても小数を読み、24 時も受け取る。
        s = rng.choice((f"{year:04}{dash}W{rng.choice((1, 52, 53, 53, rng.randrange(55))):02}{dash}{rng.randrange(9)}", f"{year:04}{dash}{rng.choice((1, 365, 366, 366, rng.randrange(368))):03}",
                        f"{year:04}{dash}{rng.randrange(1, 13):02}{dash}{rng.randrange(1, 32):02}"))
        if rng.random() < .3:
            s += "T" + clock(3).replace("24", "23", 1) + rng.choice(("+09:00", "-0330", "+05"))
        yield {"op": "iso8601", "a": s}

    for _ in range(4000):
        n = lambda: rng.choice((1, 2, 30, 90, rng.randrange(10000)))
        part = lambda units: "".join(f"{n()}{u}" for u in units if rng.random() < .4)
        if rng.random() < .3:
            # 本物が書き出せるのは 1000 分の 1 秒まで。
            s = part("YMD") + rng.choice(("T1H", f"T{n()}M", f"T{part('HM')}{n()}.{rng.choice(('5', '25', '007', '125'))[:3].ljust(3, '1')}S", f"T{n()}S"))
            yield {"op": "iso8601.duration", "a": "P" + s, "n": 1}
            continue
        time = part("HMS")
        if time and rng.random() < .5:
            time = time[:-1] + rng.choice(".,") + "".join(rng.choice("0123456789") for _ in range(rng.randrange(1, 13))) + time[-1]
        s = rng.choice(("", "", "-", "+")) + "P" + part("YMWD") + ("T" + time if time else rng.choice(("", "", "T")))
        s = rng.choice((s, s, s, s.lower(), mutated(s, "0123456789PYMWDTHS.,-"), "P4294967296Y", "P4294967295M", "P18446744073709551615D", "PT18446744073709551616S"))
        yield {"op": "iso8601.duration", "a": s}


def _vlq(n):
    n, out = abs(n) << 1 | (n < 0), ""
    while True:
        out += "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"[n & 31 | (32 if n > 31 else 0)]
        n >>= 5
        if not n:
            return out


def _source_map():
    sources = rng.sample(("a.js", "b.js", "/c.ts", "https://x.example/d.js", "é \"\t\x01/日本", "", "a.js"), rng.randrange(5))
    names, lines, last = rng.sample(("a", "$b", "名", "f", ""), rng.randrange(4)), [], [0] * 5
    for _ in range(rng.randrange(5)):
        last[0], line = 0, []
        for _ in range(rng.randrange(5)):
            # 桁は戻ってもよい。
            new = [max(0, last[0] + rng.choice((0, 1, 5, 40, 100000, -3))), rng.randrange(len(sources) or 1), rng.choice((0, 3, 2**31 - 1, rng.randrange(1000))), rng.randrange(100), rng.randrange(len(names) or 1)]
            size = rng.choice((1, 4, 4, *[5] * bool(names))) if sources else 1
            line.append("".join(_vlq(b - a) for a, b in zip(last[:size], new)))
            last[:size] = new[:size]
        lines.append(",".join(line))
    m = {"version": 3, "sources": sources, "names": names, "mappings": ";".join(lines)}
    if rng.random() < .3:
        m["file"] = rng.choice(("out.js", None))
    if rng.random() < .3:
        m["sourceRoot"] = rng.choice(("", "/", "src", "src/", "https://x.example/"))
    if rng.random() < .3:
        m["sourcesContent"] = [rng.choice((None, "let é\n")) for _ in range(rng.randrange(5))]
    if rng.random() < .3:
        m["ignoreList"] = sorted(rng.sample(range(5), rng.randrange(3)))
    return m


def sourcemap():
    for _ in range(4000):
        m = _source_map()
        if rng.random() < .4:
            sections = []
            for i in range(rng.randrange(4)):
                # 本物は、使われたソースについてだけ ignoreList を残す。
                part = {k: v for k, v in _source_map().items() if k != "ignoreList"}
                if rng.random() < .1:
                    part = {"version": 3, "sections": [{"offset": {"line": 1, "column": 2}, "map": part}]}
                sections.append({"offset": {"line": rng.choice((i * 6, i * 6, rng.randrange(9))), "column": rng.randrange(9)}, **({"map": part} if rng.random() < .95 else {"url": "x"})})
            m = {"version": 3, "sections": sections, "file": "all.js"}
        elif rng.random() < .3 and m["mappings"]:
            m["mappings"] = mutated(m["mappings"], "ACDgz9,;+/")
        s = json.dumps(m, ensure_ascii=rng.random() < .5)
        if rng.random() < .2:
            s = rng.choice((")]}'\n", ")]}'\r\n", ")]}'", "]\n\n", " ")) + s
        elif rng.random() < .1:
            s = rng.choice((s[:rng.randrange(len(s))], s.replace('"names"', '"nam"'), s.replace("[", "{", 1), s.replace('"version": 3', '"version": "3"')))
        yield {"op": "sourcemap", "a": s, "xs": [x for _ in range(6) for x in (rng.randrange(7), rng.choice((0, 1, 5, 6, 40, rng.randrange(100), 2**32 - 1)))]}
    for _ in range(1000):
        data = base64.b64encode(json.dumps(_source_map()).encode()).decode()
        url = rng.choice(("a.js.map", " https://x.example/a%20b.map ", "", f"data:application/json;base64,{data}", f"data:application/json;charset=utf-8;base64,{data}", f"data:application/json;base64,{data[:-3]}", f"data:text/plain;base64,{data}", "data:"))
        yield {"op": "sourcemap.url", "a": rng.choice(("", "f();\n", "f()\r\n// x\n")) + rng.choice(("//# ", "//# ", "//@ ", "//", "// # ")) + "sourceMappingURL=" + url + rng.choice(("", "\n", "\r\n", "\n\n// end"))}


_KINDS = {1: "B", 2: "B", 3: "H", 4: "I", 5: "II", 6: "b", 7: "B", 8: "h", 9: "i", 10: "ii", 11: "f", 12: "d", 13: "I", 16: "Q", 17: "q", 18: "Q"}


def _ifd(entries, order, at, big=False, following=0):
    """at に置く、TIFF の値の表。entries は (番号, 型, 数の列) で、分数の型では分子と分母を順に並べる。値は表の後ろに続ける。"""
    count, step, word = ("Q", 20, "Q") if big else ("H", 12, "I")
    room, table = struct.calcsize(word), b""
    start = at + struct.calcsize(count) + step * len(entries) + room
    values = b""
    for tag, kind, xs in entries:
        raw = struct.pack(order + _KINDS[kind] * (len(xs) // len(_KINDS[kind])), *xs)
        table += struct.pack(order + "HH" + word, tag, kind, len(xs) // len(_KINDS[kind]))
        if len(raw) <= room:
            table += raw.ljust(room, b"\0")
        else:
            table += struct.pack(order + word, start + len(values))
            values += raw + bytes(len(raw) % 2)
    return struct.pack(order + count, len(entries)) + table + struct.pack(order + word, following and start + len(values)) + values


def _lzw(data):
    table, width, bits, last = {bytes([i]): i for i in range(256)}, 9, "100000000", b""
    size = 258
    for b in data:
        now = last + bytes([b])
        if now in table:
            last = now
            continue
        bits += f"{table[last]:0{width}b}"
        table[now], size, last = size, size + 1, bytes([b])
        if size + 1 > 1 << width and width < 12:
            width += 1
        if size > 4093:
            bits += f"{256:0{width}b}"
            table, width, size = {bytes([i]): i for i in range(256)}, 9, 258
    if last:
        bits += f"{table[last]:0{width}b}"
        if size + 2 > 1 << width and width < 12:
            width += 1
    # 本物は、最後の符号の後ろに余りがないと、終わりを見落とすことがある。
    bits += f"{257:0{width}b}" + "0" * 64
    return _bits(bits)


def _pack_bits(data):
    out, i = b"", 0
    while i < len(data):
        n = rng.randrange(1, 129)
        run = len(data[i:i + n]) - len(data[i:i + n].lstrip(data[i:i + 1]))
        if run > 1:
            out += bytes([257 - run, data[i]])
            i += run
        else:
            out += bytes([len(data[i:i + n]) - 1]) + data[i:i + n]
            i += n
        if rng.random() < .1:
            out += b"\x80"
    return out


def _tiff_page(order, big):
    """(値の表の項目, 詰めた画素の列)。"""
    w, h = rng.randrange(1, 12), rng.randrange(1, 12)
    photometric, colors = rng.choice(((0, 1), (1, 1), (1, 1), (2, 3), (2, 3), (3, 1), (5, 4)))
    extra = rng.choice(([], [], [], [1], [2], [0], [2, 0])) if photometric else []
    bits = rng.choice((8, 8, 16)) if photometric in (2, 5) or extra else rng.choice((1, 2, 4, 8, 16) if photometric != 3 else (1, 2, 4, 8))
    # 本物は、捨てる標本があるときの予測を誤る。
    predictor = 2 if bits > 4 and rng.random() < .4 and 0 not in extra else 1
    count = colors + len(extra)
    planar = count > 1 and rng.random() < .3
    compression = rng.choice((1, 5, 8, 32946, 32773) + (4, 4) * (bits * count == 1))
    # 本物は、標本を捨てるとタイルの右の余りを次の行に書き、画像を壊す。
    tile = 0 not in extra and rng.random() < .4
    cw, ch = (rng.choice((8, 16, 32)), rng.choice((16, rng.randrange(1, 9)))) if tile else (w, rng.randrange(1, h + 3))
    # 本物は、面に分けたタイルが画像の下にはみ出すと panic する。
    if tile and planar:
        h = ch * rng.randrange(1, 4) if ch < 9 else ch
    chunks = []
    noise = rng.choice((1, 4, 1 << bits))
    for _ in range(count if planar else 1):
        for top in range(0, h, ch):
            for _ in range(0, w, cw):
                data, rows = b"", []
                # 最後の帯は短くてよい。
                for _ in range(ch if tile else min(ch, h - top)):
                    row = [min(rng.randrange(noise), (1 << bits) - 1) for _ in range(cw * (1 if planar else count))]
                    if bits > 4:
                        data += struct.pack(order + ("B" if bits == 8 else "H") * len(row), *row)
                    else:
                        s = "".join(f"{v:0{bits}b}" for v in row)
                        data += int(s.ljust(-(-len(s) // 8) * 8, "0"), 2).to_bytes(-(-len(s) // 8), "big")
                    rows.append([x for x in range(cw) if bits == 1 and row[x] != (x and row[x - 1])])
                chunks.append({1: bytes, 4: lambda _: _bits(_fax_g4(rows, cw)), 5: _lzw, 32773: _pack_bits}.get(compression, zlib.compress)(data))
    word = 16 if big and rng.random() < .5 else 4
    entries = [(256, rng.choice((3, 4)), [w]), (257, rng.choice((3, 4)), [h]), (258, 3, [bits] * rng.choice((1, count))), (259, 3, [compression]), (262, 3, [photometric]),
               (274, 3, [rng.randrange(1, 9)]), (277, 3, [count]), (282, 5, [rng.randrange(99), rng.randrange(9)]), (305, 2, [*b"a name\0"[-rng.randrange(1, 8):]]),
               (317, 3, [predictor]), (284, 3, [2 if planar else 1]), (339, 3, [1] * count), (700, rng.choice((6, 8, 9)), [-3, 5, 7]), (701, rng.choice((11, 12)), [.5, -1.25]),
               (702, 10, [-1, 2, 3, -4]), (703, rng.choice((1, 7)), [1, 2, 3, 4, 5, 6, 7, 8, 9])]
    entries += [(322, 4, [cw]), (323, 4, [ch])] if tile else [(278, 4, [ch])]
    entries = [e for e in entries if e[0] not in (259, 277, 284, 317, 339) or e[2][0] != 1 or rng.random() < .8]
    if extra:
        entries.append((338, 3, extra))
    if photometric == 3:
        entries.append((320, 3, [rng.randrange(65536) for _ in range(3 << bits)]))
    return entries, chunks, (324, 325) if tile else (273, 279), word


def tiff():
    for _ in range(3000):
        order, big = rng.choice("<>"), rng.random() < .3
        head = {"<": b"II", ">": b"MM"}[order] + struct.pack(order + ("HHHQ" if big else "HI"), *((43, 8, 0, 16) if big else (42, 8)))
        pages = [_tiff_page(order, big) for _ in range(rng.choice((1, 1, 1, 2, 3)))]

        def build(gray):
            out = head
            for k, (entries, chunks, (places, sizes), word) in enumerate(pages):
                entries = [(t, kind, [1] if gray and t == 262 else xs) for t, kind, xs in entries]
                # 画素の位置は表の大きさで決まるので、仮の位置で 1 度作って測る。
                for at in (0, None):
                    at = len(out) + size if at is None else at
                    starts = [at + sum(map(len, chunks[:i])) for i in range(len(chunks))]
                    whole = sorted(entries + [(places, word, starts), (sizes, word, [*map(len, chunks)])])
                    table = _ifd(whole, order, len(out), big, 0)
                    size = len(table)
                pixels = b"".join(chunks)
                pixels += bytes(len(pixels) % 2)
                if k + 1 < len(pages):
                    where = (8 + 20 * len(whole) if big else 2 + 12 * len(whole))
                    table = table[:where] + struct.pack(order + ("Q" if big else "I"), len(out) + size + len(pixels)) + table[where + (8 if big else 4):]
                out += table + pixels
            return out
        palettes = {dict((t, xs) for t, _, xs in p[0])[262] == [3] for p in pages}
        if len(palettes) == 2:
            continue
        data = build(False)
        case = {"op": "tiff", "p": [*data], "n": rng.choice((274, 282, 305, 700, 701, 702, 703, 9))}
        if palettes == {True}:
            case |= {"a": "palette", "q": [*build(True)]}
        elif len(pages) == 1 and rng.random() < .4:
            entries = len(pages[0][0]) + 2
            end = 24 + 20 * entries if big else 10 + 12 * entries
            case["p"] = _damaged(data, range(end, end + (8 if big else 4)))
            case["b"] = "damaged"
        yield case


def _packable():
    """よく縮むもの、縮まないもの、途中で性質の変わるもの。"""
    out = b""
    for _ in range(rng.choice((1, 1, 2, 5))):
        n = min(int(rng.expovariate(1 / 150)), 3000)
        out += rng.choice((
            lambda: rng.randbytes(n),
            lambda: bytes(rng.choices(range(rng.choice((2, 4, 30, 256))), k=n)),
            lambda: rng.randbytes(1) * n,
            lambda: (rng.randbytes(rng.randrange(1, 40)) * n)[:n],
            lambda: " ".join(rng.choices(("the", "of", "match", "length", "a", "distance", "\n"), k=n // 5)).encode(),
            lambda: out[rng.randrange(len(out) + 1):][:n],
        ))()
    return out


def zopfli():
    for _ in range(500):
        yield {"op": "zopfli", "a": rng.choice(("", "gzip", "zlib")), "p": [*_packable()], "n": rng.choice((1, 2, 5, 15)), "xs": [rng.choice((1, 3, 1 << 40)), rng.choice((1, 2, 15))]}


def _fax_codes(name):
    """移植が持っている符号の表。正しいかどうかは、本物が読めるかどうかでわかる。"""
    source = (Path(__file__).parents[3] / "pkgs/fax/fax.blood").read_text()
    return " ".join(re.findall(r'"([01 ]+)"', source.split(f"const {name}:")[1].split("]\n")[0])).split()


def _fax_run(black, n):
    codes = _fax_codes("BLACK" if black else "WHITE") + _fax_codes("BOTH")
    out = ""
    # 64 の倍数は、何回に分けてもよい。
    while n >= 64:
        k = rng.randrange(1, min(n // 64, 40) + 1) if rng.random() < .1 else min(n // 64, 40)
        out += codes[63 + k]
        n -= 64 * k
    return out + codes[n]


def _fax_rows(width):
    """行ごとの、色の変わる位置。前の行と似ていることが多い。"""
    row = []
    for _ in range(rng.randrange(1, 12)):
        kind = rng.random()
        if kind < .2:
            row = sorted(rng.sample(range(width), min(width, rng.choice((0, 1, 2, 3, 8, 30)))))
        elif kind < .8:
            row = sorted({x + rng.choice((0, 0, 1, -1, 2, -3, 4)) for x in row if rng.random() < .95} & {*range(width)})
        yield row


def _fax_g4(rows, width):
    bits, above = "", []
    for row in rows:
        at, done, start = 0, 0, True
        while at < width:
            later = [k for k, x in enumerate(above) if (x > at or start) and k % 2 == done % 2]
            turn, end = (*above[later[0]:later[0] + 2], width, width)[:2] if later else (width, width)
            now, then = [*row[done:done + 2], width, width][:2]
            if end < now and rng.random() < .97:
                bits, at = bits + "0001", end
            elif abs(now - turn) <= 3 and rng.random() < .97:
                bits, at, done = bits + {0: "1", 1: "011", -1: "010", 2: "000011", -2: "000010", 3: "0000011", -3: "0000010"}[now - turn], now, done + 1
            else:
                bits, at, done = bits + "001" + _fax_run(done % 2 == 1, now - at) + _fax_run(done % 2 == 0, then - now), then, done + 2
            start = False
        above = row
    return bits + "000000000001" * 2


def _fax_width():
    return rng.choice((rng.randrange(1, 40), rng.randrange(1, 40), 1728, rng.randrange(40, 6000)))


def _bits(bits):
    return int(bits.ljust(-len(bits) // 8 * -8, "0"), 2).to_bytes(-len(bits) // 8 * -1, "big")


def fax():
    for _ in range(3000):
        width, op = _fax_width(), rng.choice(("fax.g3", "fax.g4", "fax.encode"))
        rows = [*_fax_rows(width)]
        if op == "fax.encode":
            pixels = b"".join(_bits("".join(str(sum(x <= i for x in row) % 2) for i in range(width))) for row in rows)
            yield {"op": op, "p": [*pixels], "n": width}
            continue
        if op == "fax.g4":
            data = _bits(_fax_g4(rows, width))
        else:
            bits = ""
            for row in rows:
                ends = [*row, width]
                bits += "0" * rng.choice((11, 11, 11, 15, 40)) + "1" + "".join(_fax_run(k % 2 == 1, b - a) for k, (a, b) in enumerate(zip([0, *ends], ends)))
            data = _bits(bits + "000000000001" * 6)
        case = {"op": op, "p": [*data], "xs": [width], "n": 65535 if op == "fax.g3" else rng.choice((65535, len(rows), rng.randrange(1, len(rows) + 1)))}
        if rng.random() < .3:
            case |= {"p": [*_damaged(data)], "b": "damaged"}
        yield case


def _cfb(entries, wide):
    """entries は (名前, 種類, 子の番号, 中身, class_id, state, created, modified)。セクターの場所はばらばらに置く。"""
    size = 4096 if wide else 512
    end, free = 0xfffffffe, 0xffffffff
    blocks, table, small, small_table = [], {}, b"", []

    def put(data, pad=b"\0"):
        at = [len(blocks) + i for i in range((len(data) + size - 1) // size)]
        blocks.extend(data[i:i + size].ljust(size, pad) for i in range(0, len(data), size))
        table.update(zip(at, at[1:] + [end]))
        return at[0] if at else end

    links = [[free, free, free] for _ in entries]

    def tree(ids):
        if not ids:
            return free
        k = rng.randrange(len(ids))
        links[ids[k]][:2] = tree(ids[:k]), tree(ids[k + 1:])
        return ids[k]

    starts = []
    for i, e in enumerate(entries):
        links[i][2] = tree(sorted(e[2], key=lambda k: (len(entries[k][0].encode("utf-16-le")), entries[k][0].upper())))
        if len(e[3]) >= 4096:
            starts.append(put(e[3]))
        elif e[3]:
            count = (len(e[3]) + 63) // 64
            starts.append(len(small_table))
            small_table += [len(small_table) + i + 1 for i in range(count - 1)] + [end]
            small += e[3].ljust(64 * count, b"\0")
        else:
            starts.append(end)
    directory = b""
    for i, (name, kind, _, data, class_id, state, created, modified) in enumerate(entries):
        starts[i] = put(small) if i == 0 else starts[i]
        name = name.encode("utf-16-le")
        directory += struct.pack("<64sHBB3I16sIQQIQ", name, len(name) + 2, kind, rng.randrange(2), *links[i], class_id, state, created, modified, starts[i], len(small) if i == 0 else len(data))
    while len(directory) % size:
        directory += struct.pack("<68x3I48x", free, free, free)
    first, minis = put(directory), put(struct.pack(f"<{len(small_table)}I", *small_table), b"\xff")

    more = rng.random() < .1
    fats = 1
    while fats * size // 4 < len(blocks) + fats + more:
        fats += 1
    total = len(blocks) + fats + more + rng.choice((0, 0, 1))
    spots = rng.sample(range(total), total)
    move = lambda k: spots[k] if k < free - 9 else k
    fat = [free] * (fats * size // 4)
    for k, to in table.items():
        fat[spots[k]] = move(to)
    places = spots[len(blocks):len(blocks) + fats]
    for k in places:
        fat[k] = 0xfffffffd
    # つながりの表の場所の、ヘッダーに入らない分。小さなファイルでは空になる。
    extra = spots[len(blocks) + fats] if more else end
    if more:
        fat[extra] = 0xfffffffc
    out = [rng.randbytes(size)] * total
    for k, b in enumerate(blocks):
        out[spots[k]] = b
    for i, k in enumerate(places):
        out[k] = struct.pack(f"<{size // 4}I", *fat[i * size // 4:(i + 1) * size // 4])
    if more:
        out[extra] = struct.pack(f"<{size // 4}I", *[free] * (size // 4 - 1), end)
    head = struct.pack("<8s16x5H6x9I", bytes.fromhex("d0cf11e0a1b11ae1"), 0x3e, 4 if wide else 3, 0xfffe, 12 if wide else 9, 6,
                       0, fats, move(first), 0, 4096, move(minis), len(small_table) > 0, extra, int(more))
    head += struct.pack("<109I", *places, *[free] * (109 - fats))
    data = bytearray(head.ljust(size, b"\0") + b"".join(out))
    # 項目の始まりの番号も、混ぜた後の場所にする。
    k, i = first, 0
    while k != end:
        for j in range(size // 128):
            if i < len(entries) and (i == 0 or len(entries[i][3]) >= 4096):
                struct.pack_into("<I", data, (spots[k] + 1) * size + 128 * j + 116, move(starts[i]))
            i += 1
        k = table[k]
    return bytes(data)


CFB_NAMES = ("a", "B", "b2", "Ab", "aB", "\1CompObj", "WordDocument", "1Table", "é", "É", "яз", "Я", "ß", "x y", "名前", "𝒳", ".x", "a" * 31, "_", "^", "A_", "AZ", "a^")


def cfb():
    for _ in range(1500):
        wide = rng.random() < .1
        entries = [["Root Entry", 5, [], b"", rng.randbytes(16), 0, 0, rng.randrange(1 << 60)]]
        for i in range(rng.randrange(1, 9)):
            parent = rng.choice([k for k, e in enumerate(entries) if e[1] != 2])
            used = {entries[k][0].upper() for k in entries[parent][2]}
            name = rng.choice(CFB_NAMES)
            if name.upper() in used or name == "ß":
                continue
            entries[parent][2].append(len(entries))
            if rng.random() < .3:
                entries.append([name, 1, [], b"", rng.randbytes(16), rng.randrange(1 << 32), rng.randrange(1 << 60), rng.choice((0, 1 << 63))])
            else:
                size = rng.choice((0, 1, 63, 64, 65, rng.randrange(700), rng.choice((4095, 4096, 4097, 5000)) if rng.random() < .3 else 9))
                entries.append([name, 2, [], rng.randbytes(size), bytes(16), rng.randrange(3), 0, 0])
        data = _cfb(entries, wide)
        case, chance = {"op": "cfb"}, rng.random()
        if chance < .3:
            case["b"] = "damaged"
            # 壊すなら、中身よりも、見出しと表と項目を。
            data = bytearray(data)
            for _ in range(rng.randrange(1, 3)):
                at = rng.choice((rng.randrange(24, 84), 512 * rng.randrange(1, len(data) // 512) + rng.randrange(512)))
                data[at] = rng.choice((0, 1, 2, 255, rng.randrange(256)))
        elif chance < .4:
            case["b"] = "cut"
            data = data[:rng.randrange(len(data))]
        yield case | {"p": [*data]}


def cfb_write():
    for _ in range(1500):
        paths, xs = [], []
        for i in range(rng.randrange(1, 12)):
            kind = rng.choice((0, 1, 1, 1))
            path = "/".join(rng.sample(CFB_NAMES, rng.choice((1, 1, 2, 3))))
            if rng.random() < .3 and paths:
                path = rng.choice(paths) + "/" + path
            if rng.random() < .02:
                path = rng.choice(("a" * 32, "a:b", "a\\b", "!", "𝒳" * 16))
            if rng.random() < .05 and paths:
                kind, path = 2, rng.choice((*paths, "/", "/missing"))
            paths.append(rng.choice(("", "/")) + path.lstrip("/") if path != "/" else path)
            xs += [kind, rng.choice((0, 1, 64, 65, 4095, 4096, rng.randrange(900), 9000 if rng.random() < .3 else 5))]
        yield {"op": "cfb.write", "ss": paths, "xs": xs, "n": int(rng.random() < .2)}


def _font_simple():
    """1 つから 3 つの輪からなる glyf のグリフ。"""
    ends, flags, xs, ys = [], [], [], []
    for _ in range(rng.randrange(1, 4)):
        # 線の外の 1 点だけの輪を、本物は始まりのない輪として返す。
        count = rng.choice((2, 3, 4, 5, 9))
        ends.append((ends[-1] + 1 if ends else 0) + count - 1)
        for _ in range(count):
            flags.append(int(rng.random() < .6))
            for out, short, same in ((xs, 2, 16), (ys, 4, 32)):
                kind = rng.randrange(4)
                if kind == 0:
                    flags[-1] |= same
                elif kind == 1:
                    out.append(struct.pack(">h", rng.randrange(-900, 900)))
                else:
                    flags[-1] |= short | (same if kind == 3 else 0)
                    out.append(bytes([rng.randrange(256)]))
    packed, i = b"", 0
    while i < len(flags):
        run = 1
        while i + run < len(flags) and flags[i + run] == flags[i]:
            run += 1
        packed += bytes([flags[i] | 8, run - 1]) if run > 1 else bytes([flags[i]])
        i += run
    hints = rng.randbytes(rng.randrange(3))
    return struct.pack(f">h8x{len(ends)}HH", len(ends), *ends, len(hints)) + hints + packed + b"".join(xs) + b"".join(ys)


def _font_glyf(count):
    glyphs = []
    for i in range(count):
        if rng.random() < .15:
            glyphs.append(b"")
        elif i and rng.random() < .3:
            parts = b""
            uses = rng.randrange(1, 4)
            for k in range(uses):
                wide, scale = rng.random() < .5, rng.choice((0, 0, 8, 64, 128))
                flags = 2 | wide | scale | (32 if k + 1 < uses else 0) | rng.choice((0, 4, 0x200))
                parts += struct.pack(">HH", flags, rng.randrange(i)) + struct.pack(">hh" if wide else ">bb", rng.randrange(-120, 120), rng.randrange(-120, 120))
                parts += b"".join(struct.pack(">h", rng.randrange(-20000, 20000)) for _ in range({0: 0, 8: 1, 64: 2, 128: 4}[scale]))
            glyphs.append(struct.pack(">h8x", -1) + parts)
        else:
            glyphs.append(_font_simple())
    long = rng.randrange(2)
    data, at = b"", [0]
    for g in glyphs:
        data += g + b"\0" * (len(g) % 2)
        at.append(len(data))
    return long, struct.pack(f">{count + 1}{'I' if long else 'H'}", *(at if long else [n // 2 for n in at])), data


def _cff_number(n):
    if n == int(n):
        n = int(n)
        if -107 <= n <= 107 and rng.random() < .9:
            return bytes([n + 139])
        if 108 <= abs(n) <= 1131 and rng.random() < .8:
            return bytes([(247 if n > 0 else 251) + (abs(n) - 108 >> 8), abs(n) - 108 & 255])
        return struct.pack(">Bh", 28, n)
    return struct.pack(">Bi", 255, int(n * 65536))


def _cff_index(items):
    if not items:
        return b"\0\0"
    at, size = 1, rng.choice((2, 3, 4))
    out = struct.pack(">HB", len(items), size)
    for x in (b"", *items):
        at += len(x)
        out += at.to_bytes(size, "big")
    return out + b"".join(items)


def _cff_glyph(local, shared, ending, hinted):
    """線を引く命令の並び。一部は手続きにして local か shared に加える。"""
    n = lambda: rng.choice((rng.randrange(-200, 200), rng.randrange(-60, 60), rng.randrange(-60, 60) + .5, rng.randrange(-1200, 1200)))
    say = lambda count, op: b"".join(_cff_number(n()) for _ in range(count)) + bytes(op)
    parts = [b""]
    wide = rng.random() < .5
    if hinted and rng.random() < .3:
        stems = rng.randrange(1, 9)
        parts.append(say(2 * stems + wide, [rng.choice((1, 18))]))
        if rng.random() < .5:
            more = rng.randrange(3)
            stems += more
            parts.append(say(2 * more, [rng.choice((19, 20))]) + rng.randbytes((stems + 7) // 8))
        wide = False
    for _ in range(rng.randrange(1, 4)):
        kind = rng.choice((4, 21, 22))
        parts.append(say((2 if kind == 21 else 1) + wide, [kind]))
        wide = False
        for _ in range(rng.randrange(1, 5)):
            k = rng.randrange(1, 4)
            count, op = rng.choice(((2 * k, [5]), (k, [6]), (k, [7]), (6 * k, [8]), (6 * k + 2, [24]), (6 + 2 * k, [25]), (4 * k + k % 2, [26]), (4 * k + k % 2, [27]),
                                    (4 * k + rng.randrange(2), [30]), (4 * k + rng.randrange(2), [31]), (7, [12, 34]), (13, [12, 35]), (9, [12, 36]), (11, [12, 37])))
            parts.append(say(count, op))
    parts.append(ending)
    if rng.random() < .5:
        k = rng.randrange(1, len(parts))
        to, op = rng.choice(((local, 10), (shared, 29)))
        to.append(b"".join(parts[k:k + 2]) + rng.choice((b"", b"\x0b") if k + 2 < len(parts) else (b"",)))
        parts[k:k + 2] = [_cff_number(len(to) - 108) + bytes([op])]
    return b"".join(parts)


def _font_cff(count):
    parts = rng.choice((1, 1, 2, 3))
    owner = [rng.randrange(parts) for _ in range(count)]
    # 標準の符号が 65 から 90 の字の名前は 34 から 59。
    names = sorted(rng.sample(range(34, 60), count - 1))
    local, shared, glyphs = [[] for _ in range(parts)], [], []
    for i in range(count):
        ending = b"\x0e"
        if parts == 1 and i > 2 and rng.random() < .4:
            ending = b"".join(map(_cff_number, (rng.randrange(-300, 300), rng.randrange(-300, 300), *(names[rng.randrange(2)] + 31 for _ in range(2))))) + ending
        # 重ねる字の側にヒントがあると、本物は前の字のヒントの数を引き継いで読み誤る。
        glyphs.append(_cff_glyph(local[owner[i]], shared, ending, i not in (1, 2)))
    offset = lambda n: struct.pack(">Bi", 29, n)
    kind = rng.randrange(3)
    charset = bytes([kind]) + b"".join(struct.pack(">H", x) + bytes(kind) for x in names)
    ids = [min(i, 255) for i in owner]
    select = b"\0" + bytes(ids)
    if rng.random() < .5:
        runs = [(i, x) for i, x in enumerate(ids) if i == 0 or ids[i - 1] != x]
        select = struct.pack(">BH", 3, len(runs)) + b"".join(struct.pack(">HB", *r) for r in runs) + struct.pack(">H", count)

    def build(at):
        top = offset(at.get("charset", 0)) + b"\x0f" + offset(at.get("chars", 0)) + b"\x11"
        if parts > 1:
            top = _cff_number(391) * 2 + b"\x8b\x0c\x1e" + top + offset(at.get("fonts", 0)) + b"\x0c\x24" + offset(at.get("select", 0)) + b"\x0c\x25"
        else:
            top += offset(at.get("size0", 0)) + offset(at.get("private0", 0)) + b"\x12"
        # 小数は、文字の行列にしか使わない。
        top += b"\x1e\x0a\x00\x1f\x8b\x8b\x1e\x0a\x00\x1f\x8b\x8b\x0c\x07"
        rng.setstate(state)
        out = b"\1\0\4\2" + _cff_index([b"Name"]) + _cff_index([top]) + _cff_index([b"Adobe", b"Identity"]) + _cff_index(shared)
        for name, piece in (("charset", charset), ("select", select), ("chars", _cff_index(glyphs)),
                            ("fonts", _cff_index([offset(at.get(f"size{i}", 0)) + offset(at.get(f"private{i}", 0)) + b"\x12" for i in range(parts)]))):
            at[name] = len(out)
            out += piece
        for i in range(parts):
            at[f"private{i}"] = len(out)
            private = _cff_number(500) + b"\x14"
            if local[i]:
                private += offset(len(private) + 6) + b"\x13"
            at[f"size{i}"] = len(private)
            out += private + (_cff_index(local[i]) if local[i] else b"")
        return out

    state, at = rng.getstate(), {}
    build(at)
    return build(at)


def _font_cmap(count):
    def table():
        kind = rng.choice((0, 4, 4, 4, 6, 10, 12, 12, 13, 14, 2))
        glyph = lambda: rng.randrange(1, count + 1)
        if kind == 0:
            return kind, struct.pack(">3H", 0, 262, 0) + bytes(rng.choice((0, glyph())) for _ in range(256))
        if kind == 6 or kind == 10:
            first, glyphs = rng.randrange(32, 100), [glyph() for _ in range(rng.randrange(30))]
            head = struct.pack(">5H", 6, 10 + 2 * len(glyphs), 0, first, len(glyphs)) if kind == 6 else struct.pack(">HHIIII", 10, 0, 20 + 2 * len(glyphs), 0, first, len(glyphs))
            return kind, head + struct.pack(f">{len(glyphs)}H", *glyphs)
        marks = sorted(rng.sample(range(32, 160), 2 * rng.randrange(1, 6)))
        ranges = [*zip(marks[::2], marks[1::2])]
        if kind == 4:
            ranges.append((0xffff, 0xffff))
            n, extra, deltas, offsets = len(ranges), [], [], []
            for i, (a, b) in enumerate(ranges):
                if a < 0xffff and rng.random() < .4:
                    offsets.append(2 * (n - i + len(extra)))
                    extra += [rng.choice((0, glyph())) for _ in range(b - a + 1)]
                    deltas.append(rng.randrange(2))
                else:
                    offsets.append(rng.choice((0, 0, 0xffff)))
                    deltas.append(glyph() - a & 0xffff if a < 0xffff else 1)
            body = struct.pack(f">4H{n}HH{n}H{n}H{n}H{len(extra)}H", 2 * n, 0, 0, 0, *(b for _, b in ranges), 0, *(a for a, _ in ranges), *deltas, *offsets, *extra)
            return kind, struct.pack(">3H", 4, 6 + len(body), 0) + body
        if kind == 14:
            plain = b"".join(struct.pack(">I", a << 8 | b - a) for a, b in ranges)
            special = b"".join(struct.pack(">IH", c, glyph())[1:] for c in sorted(rng.sample(range(32, 160), 9)))
            at = 10 + 22
            out = struct.pack(">HII", 14, at + 8 + len(plain) + len(special), 2)
            out += struct.pack(">I", 0xfe00)[1:] + struct.pack(">II", rng.choice((0, at)), at + 4 + len(plain)) + struct.pack(">I", 0xe0100)[1:] + struct.pack(">II", at, 0)
            return kind, out + struct.pack(">I", len(ranges)) + plain + struct.pack(">I", 9) + special
        if kind in (12, 13):
            if rng.random() < .5:
                ranges.append((0x1f600, 0x1f610))
            return kind, struct.pack(">HHIII", kind, 0, 16 + 12 * len(ranges), 0, len(ranges)) + b"".join(struct.pack(">3I", a, b, glyph()) for a, b in ranges)
        return kind, struct.pack(">3H", kind, 6, 0) + bytes(520)

    tables = [table() for _ in range(rng.randrange(1, 5))]
    head, body = struct.pack(">HH", 0, len(tables)), b""
    for kind, t in tables:
        platform, encoding = (0, 5) if kind == 14 else rng.choice(((0, 3), (0, 4), (3, 1), (3, 10), (1, 0), (3, 0)))
        head += struct.pack(">HHI", platform, encoding, 4 + 8 * len(tables) + len(body))
        body += t
    return head + body


def _font_kern(count):
    apple = rng.random() < .3
    tables = []
    for _ in range(rng.randrange(1, 4)):
        head = 8 if apple else 6
        if rng.random() < .6:
            kind = 0
            pairs = sorted({(rng.randrange(count), rng.randrange(count)) for _ in range(rng.randrange(1, 12))})
            body = struct.pack(">4H", len(pairs), 0, 0, 0) + b"".join(struct.pack(">HHh", *p, rng.randrange(-90, 90)) for p in pairs)
        else:
            kind = 2
            rows, columns = rng.randrange(1, 4), rng.randrange(1, 4)
            values = head + 8
            left = values + 2 * rows * columns
            right = left + 4 + 2 * count
            body = struct.pack(">4H", 2 * columns, left, right, values) + struct.pack(f">{rows * columns}h", *(rng.randrange(-90, 90) for _ in range(rows * columns)))
            body += struct.pack(f">HH{count}H", 0, count, *(values + 2 * columns * rng.randrange(rows) for _ in range(count)))
            body += struct.pack(f">HH{count}H", 0, count, *(2 * rng.randrange(columns) for _ in range(count)))
        # 横書きの印と、字を上下に動かす印。
        flags = rng.choice((0, 0, 0, 0x80, 0x40)) if apple else rng.choice((1, 1, 1, 0, 5))
        tables.append((struct.pack(">IBBH", 8 + len(body), flags, kind, 0) if apple else struct.pack(">HHBB", 0, 6 + len(body), kind, flags)) + body)
    return (struct.pack(">HHI", 1, 0, len(tables)) if apple else struct.pack(">HH", 0, len(tables))) + b"".join(tables)


def _font_name():
    records, texts = b"", b""
    count = rng.randrange(5)
    for _ in range(count):
        platform, encoding = rng.choice(((3, 1), (3, 0), (0, 3), (1, 0), (3, 10)))
        text = rng.choice(("Name", "Bold", "名前", "𝒳y", "")).encode("utf-16-be") if platform != 1 else b"Name"
        if rng.random() < .1:
            text = rng.choice((b"\xd8\x00", b"\0a\0", b"\xdc\x00\0a"))
        records += struct.pack(">6H", platform, encoding, rng.choice((0x409, 0x411, 0)), rng.randrange(20), len(text), len(texts))
        texts += text
    return struct.pack(">3H", 0, count, 6 + 12 * count) + records + texts


def ttf():
    for _ in range(1500):
        count = rng.randrange(2, 9)
        small = lambda: rng.choice((0, rng.randrange(-900, 900)))
        metrics = rng.randrange(1, count + 1)
        tables = {
            b"hhea": struct.pack(">4x3h24xH", small(), small(), small(), metrics),
            b"maxp": struct.pack(">IH", 0x5000, count),
            b"hmtx": b"".join(struct.pack(">Hh", rng.randrange(2000), small()) for _ in range(metrics)) + struct.pack(f">{count - metrics}h", *(small() for _ in range(count - metrics))),
            b"cmap": _font_cmap(count), b"name": _font_name(), b"kern": _font_kern(count),
            b"post": struct.pack(">IihhI16x", 0x30000, rng.choice((0, -12 << 16, 0x18000)), small(), small(), rng.randrange(2)),
        }
        version = rng.randrange(6)
        os2 = bytearray(rng.randbytes((78, 86, 96, 96, 96, 100)[version]))
        struct.pack_into(">H2xHH", os2, 0, version, rng.choice((400, 700, 350)), rng.randrange(11))
        struct.pack_into(">H", os2, 62, rng.choice((0, 1, 32, 64, 128, 161)))
        struct.pack_into(">5h", os2, 68, *(small() for _ in range(5)))
        tables[b"OS/2"] = bytes(os2)
        long, kind = 0, rng.choice((b"\0\1\0\0", b"true"))
        if rng.random() < .5:
            long, tables[b"loca"], tables[b"glyf"] = _font_glyf(count)
        else:
            tables[b"CFF "], kind = _font_cff(count), b"OTTO"
        tables[b"head"] = struct.pack(">18xH30xHH", rng.choice((16, 1000, 2048, 16384)), long, 0)
        for name in rng.sample((b"name", b"kern", b"post", b"OS/2", b"hmtx", b"cmap"), rng.choice((0, 0, 1, 2))):
            del tables[name]
        names = [*tables]
        rng.shuffle(names)
        group = rng.random() < .1
        start = 16 if group else 0
        data = (struct.pack(">4sIII", b"ttcf", 0x10000, 1, start) if group else b"") + kind + struct.pack(">4H", len(names), 0, 0, 0)
        at = start + 12 + 16 * len(names)
        for name in names:
            data += struct.pack(">4sIII", name, 0, at, len(tables[name]))
            at += len(tables[name])
        data += b"".join(tables[name] for name in names)
        case = {"op": "ttf", "p": [*data], "n": int(rng.random() < .03), "xs": [*range(30, 165, 2), 0xffff, 0x1f605], "ys": [40, 0xfe00, 41, 0xfe00, 80, 0xe0100, 81, 0xe0100, 90, 0xfe01]}
        if rng.random() < .25:
            # 自分を部品として 2 度使うグリフを、本物は 2 の 32 乗回たどるので、glyf と loca は変えない。
            spare = {i for name in (b"glyf", b"loca") if name in tables for i in range(data.index(tables[name]), data.index(tables[name]) + len(tables[name]))}
            case |= {"b": "damaged", "p": _damaged(data, spare)}
        yield case


def _same_bytes(case, rust, blood):
    """本物の "%c" は、127 より大きい数を 1 バイトではなく UTF-8 で書く。"""
    return rust == blood or "error" not in (rust, blood) and bytes(rust).decode().encode("latin1", "replace") == bytes(blood)


def _same_moment(case, rust, blood):
    """本物は、週の日付と通し番号の日付、小数のあるずれを扱わない(後者は受け取る)。時間帯の名前の部分が数字や記号で始まるのも許す。"""
    a = case["a"]
    return rust == blood or rust == "error" and re.match(r"([+-]\d\d)?\d{4}-?(\d{3}(?!\d)|W)", a) or blood == "error" and re.search(r"\d[+-][\d:]+[.,]\d|/[-+\d]|[[/]\.{1,2}[]/]", a)


def _same_time(case, rust, blood):
    """本物は、始めの部分が月と日や年と月とも読めるものを、その先を見ずに誤りとする。"""
    return rust == blood or rust == "error" and re.match(r"\d\d-?\d\d|\d{4}-?\d\d", case["a"]) or blood == "error" and re.search(r"[+-][\d:]+[.,]\d", case["a"])


def _same_duration(case, rust, blood):
    """本物は、同じ単位が 2 つ続いても後のものを返し、"T" の前の小数点を読み飛ばす。"""
    return rust == blood or blood == "error" and re.search(r"([YMWDHS])[\d.,]*\1", case["a"].upper())


def _same_map(case, rust, blood):
    """本物は、64 ビットまでの数を 32 ビットに切り詰める。"""
    return rust == blood or blood == "error" and re.search(r"[g-z0-9+/]{6}", case["a"])


def _same_image(case, rust, blood):
    """壊れたファイルで、どこまで調べるかは違う。本物は、読まない画素や捨てる面の誤りにも気付くが、圧縮しない帯の長さは見ない。"""
    return rust == blood or "b" in case and "error" in (rust, blood)


def _same_fax(case, rust, blood):
    """本物は、行の途中の終わりの印、短すぎる行の終わり、幅を越える並びを見逃し、終わりの印がないと最後の数ビットを読めない。"""
    return rust == blood or "b" in case and "error" in (rust, blood)


def _same_storage(case, rust, blood):
    """壊れたファイルで、本物は兄弟の順や色も調べ、終わりを越えたつながりはそこで終わりとみなす。"""
    return rust == blood or "b" in case and "error" in (rust, blood)


def _same_font(case, rust, blood):
    """壊れた表を、本物はまるごと、ときには後ろの表も一緒に捨てる。こちらは読める所まで読むので、線だけを比べる。"""
    if rust == blood or "b" not in case or "error" in (rust, blood):
        return rust == blood or "b" in case
    count = int(rust.split()[1]) + 1
    paths = [[part.split(" ", 4)[4] for part in out.split(";")[-count:]] for out in (rust, blood)]
    return all(a == b or not a or not b for a, b in zip(*paths))


SAME = {"ttf": _same_font, "cfb": _same_storage, "fax.g3": _same_fax, "fax.g4": _same_fax, "tiff": _same_image, "terminfo.expand": _same_bytes, "ixdtf": _same_moment, "iso8601.time": _same_time, "iso8601.duration": _same_duration, "sourcemap": _same_map}

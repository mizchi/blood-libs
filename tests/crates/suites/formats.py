"""データ形式と HTTP・メールの見出し"""
import hashlib
import json
import re

from cases import mutated, octets, rng, string

WORDS = ["a", "b", "id", "$ref", "_x1", "né", "名", "a b", "", "it's", '"q"', "ab-c", "\u0301x", "x\u0301", "0a", "A9"]
NUMBERS = ["0", "-0", "1", "-7", "42", "3.25", "-0.5", "1e5", "1E-7", "2.5e+3", "18446744073709551615", "18446744073709551616",
           "-9223372036854775808", "-9223372036854775809", "123456789012345678901234567890", "1e400", "5e-324", "0.1", "1e21", "9007199254740993"]
TEXTS = WORDS + ["\n", "\r\t", "\\", "/", "\b\f\v\0", "\u2028\u2029", "😀", "\u007f\u0080", "//", "/* */", "é\ue000", "a,]"]


def _tree(depth=3, words=WORDS, numbers=NUMBERS, texts=TEXTS, unique=False):
    """入れ子の値。object は (見出し, 値) の組の tuple で、数は文字列を包んだ list で表す。"""
    kind = rng.randrange(7 if depth else 5)
    if kind == 0:
        return rng.choice((None, True, False))
    if kind < 3:
        return float, rng.choice(numbers)
    if kind < 5:
        return rng.choice(texts)
    parts = [_tree(depth - 1, words, numbers, texts, unique) for _ in range(rng.randrange(4))]
    if kind == 5:
        return parts
    keys = rng.sample(words, len(parts)) if unique else [rng.choice(words) for _ in parts]
    return dict, [*zip(keys, parts)]


def _json(v, gap=lambda: ""):
    if isinstance(v, list):
        return f"[{gap()}" + f"{gap()},{gap()}".join(_json(x, gap) for x in v) + f"{gap()}]"
    if isinstance(v, tuple):
        if v[0] is float:
            return v[1]
        return f"{{{gap()}" + f"{gap()},{gap()}".join(json.dumps(k, ensure_ascii=rng.random() < .2) + f"{gap()}:{gap()}" + _json(x, gap) for k, x in v[1]) + f"{gap()}}}"
    return json.dumps(v, ensure_ascii=rng.random() < .2)


def _blank5():
    return rng.choice(("", "", "", "", " ", "\n", "\t ", "\u00a0\ufeff\u3000", "// x\n", "//\u2028", "/* a\n*/", "/***/", "\v\f"))


def _string5(s):
    q = rng.choice("\"'")
    out = q
    for ch in s:
        k = rng.randrange(8)
        if ch in "\n\r\\" + q:
            out += {"\n": "\\n", "\r": "\\r"}.get(ch, "\\" + ch)
        elif k == 0 and ord(ch) < 256:
            out += f"\\x{ord(ch):02X}"
        elif k == 1:
            out += json.dumps(ch)[1:-1] if ord(ch) > 0xffff else f"\\u{ord(ch):04x}"
        elif k == 2 and ch not in "0123456789bfnrtvxu":
            out += "\\" + ch
        elif k == 3:
            out += "\\\n" + ch if rng.random() < .5 else "\\\r\n" + ch
        else:
            out += ch
    return out + q


def _json5(v):
    if isinstance(v, list):
        body = ",".join(_blank5() + _json5(x) + _blank5() for x in v)
        return "[" + body + rng.choice(("", ",", _blank5())) * bool(v) + "]"
    if isinstance(v, tuple):
        if v[0] is float:
            return rng.choice((v[1], v[1], "+" + v[1].lstrip("-"), "0x" + string("0123456789abcdefABF", 34), "-0X" + string("0123abF", 9), ".5", "7.", "-.25e3", "3.e2",
                               "Infinity", "-Infinity", "NaN", "+NaN", "010", "0.0", ".", "1e", "-", "1.2.3", "0x1.8"))
        parts = []
        for k, x in v[1]:
            name = k if re.fullmatch(r"[^\W\d][\w$]*|\$\w*", k) and rng.random() < .8 else _string5(k)
            if name == k and rng.random() < .1:
                name = f"\\u{ord(k[0]):04x}" + k[1:]
            parts.append(_blank5() + name + _blank5() + ":" + _blank5() + _json5(x) + _blank5())
        return "{" + ",".join(parts) + rng.choice(("", ",")) * bool(parts) + "}"
    return _string5(v) if isinstance(v, str) else json.dumps(v)


def json5():
    for _ in range(6000):
        s = _blank5() + _json5(_tree()) + _blank5()
        yield {"op": "json5", "a": s}
        yield {"op": "json5", "a": mutated(s, "[]{},:'\"\\/* \n+-.0123eExunIN\u2028aé")}
        yield {"op": "json5", "a": string("[]{},:'\"\\/*ab01.+-eExu \n", 9)}
        plain = _tree(numbers=["0", "1", "-7", "42", "3.25", "-0.5", "18446744073709551615"])
        yield {"op": "json5.print", "a": _json(plain)}


def json_comments():
    def gap():
        return rng.choice(("", "", "", " ", "\n", "// x, \"\n", "#]\n", "/* a, */", "/* a\n é*/", "/**/", "/***/", ",", "//"))
    for _ in range(5000):
        s = _json(_tree(), gap) + gap()
        yield {"op": "json_comments", "a": s}
        yield {"op": "json_comments", "a": mutated(s, "[]{},:\"\\/*# \n1é")}
        yield {"op": "json_comments", "a": string("[]{},\"\\/*#1 \n", 9)}


def json_canonical():
    keys = WORDS + ["\ue000", "\uffff", "😀", "\ud7ff", "𐀀a", "aa", "a\0", "é", "e", "10", "1", "2"]
    for _ in range(5000):
        unique = rng.random() < .8
        yield {"op": "json_canonical", "a": _json(_tree(words=keys, unique=unique), lambda: rng.choice(("", " ")))}
        x = rng.choice((rng.random(), rng.uniform(-1e22, 1e22), rng.randrange(-2**60, 2**60), float(f"{rng.random()}e{rng.randrange(-320, 300)}")))
        yield {"op": "json_canonical", "a": f"[{x!r}]"}


def data_url():
    types = ["", "text/plain", "TEXT/Html", "image/svg+xml", "text", "/", "a/b c", "text/x-é", "*/*", " text/plain ", "a/b?c d"]
    params = [";charset=utf-8", "; Charset=UTF-8", ";CHARSET=x", ";a=b", ";A=c", ';q="a\\"b;c"', ';q="open', ";x", ";=y", ";n=", ';n=""', ';n="v" junk', ";é=1", ";b=é", ";\t k = v ", ";base64=1"]
    bodies = ["", "hello world", "%48%65%6C", "%zz%4", "100%", "日本 é", "a\tb\nc", "a,b", "PGI+", "aGk=", "aGk", "aGk==", "a G\nk", "aGkh", "%61Gk%3D", "a", "a===", "aGk/", "a-_b", "aGk=a"]
    for _ in range(6000):
        head = rng.choice(types) + "".join(rng.choice(params) for _ in range(rng.choice((0, 0, 1, 2, 3))))
        s = rng.choice(("data:", "data:", "data:", "DATA:", " da\nta:", "\x01data:", "dat:", "data")) + head
        s += rng.choice(("", "", ";base64", " ; BASE64 ", ";  base64", ";base 64")) + rng.choice((",", ",", ",", ",", "")) + string(bodies, 2)
        s += rng.choice(("", "", "", "#", "#frag ment", "#é<\n>`\"", " ", "#a,b"))
        for a in (s, mutated(s, ";,=/\"\\#% \tab4é6")):
            # 本物は、改行を除く前に % を読むので、%4␊1 を 1 文字と見ない。
            yield {"op": "data_url", "a": re.sub(r"%([0-9a-fA-F]?)[\t\n\r]+", r"%\1", a)}
        # 本物は、引用符のある値に制御文字があるかを正しい範囲で調べないので、両方は混ぜない。
        yield {"op": "data_url.mime", "a": mutated(head, ";=/\"\\ abé" if '"' in head else ";=/\\ \tab\né\x01\x7f") if rng.random() < .3 else head}


def http_range():
    for _ in range(8000):
        size = rng.choice((1, 2, 10, 50, 1000, 2**64 - 1))

        def num():
            return str(rng.choice((0, 1, 9, 49, 50, size - 1, size, size + 1, rng.randrange(60), rng.randrange(60), rng.randrange(60), 2**64, 2**64 - 1)))
        items = [rng.choice((f"{num()}-{num()}", "-".join(sorted((num(), num()), key=int)), f"{num()}-", f"-{num()}")) for _ in range(rng.choice((1, 1, 2, 3, 4)))]
        s = "bytes=" + ",".join(rng.choice(("", "", " ")) * (i > 0) + x for i, x in enumerate(items))
        # 先頭の 0 とコンマの前の空白は、規格は許すが本物は拒む。
        if rng.random() < .2:
            s = re.sub(r"\b0+(?=\d)", "", mutated(s, "bytes=,-19a+"))
        yield {"op": "http_range", "a": s, "n": size}


def _digest():
    qop = rng.choice((None, "auth", "auth", "auth,auth-int", "auth-int", "Auth , x", "none"))
    parts = [f'realm="{rng.choice(("http-auth@example.org", "a, b", 'say \\"x\\"', ""))}"', f'nonce="{rng.choice(("7ypf/xlj9XXwfDPEoM4URrv", "", "n\\\\q"))}"']
    kind = rng.choice(("MD5", "MD5-sess", "SHA-256", "SHA-256-sess", "SHA-1")) if qop else "MD5"
    parts += [f"algorithm={kind}"] * (rng.random() < .8) + ([f'qop="{qop}"'] if qop else [])
    parts += rng.choice(([], ['opaque="FQhe/qaU"'], ["userhash=true"], ["userhash=false", "stale=TRUE"], ['charset=UTF-8', 'domain="/a /b"'], ["realm=again"]))
    parts = parts[rng.random() < .05:]
    rng.shuffle(parts)
    return rng.choice(("Digest ", "Digest ", "digest ")) + rng.choice((", ", ",", " ,\t")).join(parts), qop


def http_auth():
    for _ in range(5000):
        offers, only = [], False
        for _ in range(rng.choice((1, 1, 2, 3))):
            kind = rng.randrange(6)
            if kind < 3:
                s, qop = _digest()
                offers.append(s)
                only |= qop == "auth-int"
            else:
                offers.append(("Basic realm=\"foo\"", "Negotiate", 'basic Realm = x, charset="UTF-8"')[kind - 3])
        s = rng.choice((", ", ",", " , , ")).join(offers)
        yield {"op": "http_auth.answer", "a": s, "b": rng.choice(("f2/wE4q74E6zIJEtWaHKaf5wv/H5QzzpXusqGemxURZJ", 'c"\\')), "n": 1 if only else rng.randrange(2),
               "p": (body := octets(20)), "q": [*hashlib.md5(bytes(body)).hexdigest().encode()], "r": [*hashlib.sha256(bytes(body)).hexdigest().encode()],
               "ss": [rng.choice(("GET", "POST")), rng.choice(("/dir/index.html", '/a?b="c"', "*")), rng.choice(("Mufasa", "J\u00e4s\u00f8n Doe", 'a"b\\', "用户'*%", "x\ny")), rng.choice(("Circle of Life", "", "пароль"))]}
        yield {"op": "http_auth", "a": s}
        yield {"op": "http_auth", "a": mutated(s, ', ="\\ab\t')}
        yield {"op": "http_auth", "a": string(', ="\\ab', 10)}


INI_WORDS = ["a", "b", "a b", "名前", "a.b", "", "x\\ty", "\\=", "\\x0041", "\\x00e9 z", 'q\\"q', "it's", "\\\\", "a\\", "\\q", "\\x12"]


def ini():
    def word(more=()):
        return rng.choice(INI_WORDS + [*more])
    for _ in range(5000):
        lines = []
        for _ in range(rng.randrange(1, 7)):
            kind, pad = rng.randrange(8), rng.choice(("", "", " ", "\t"))
            if kind == 0:
                lines.append(rng.choice(("; note = 1", "# [x]", "", " ", ";")))
            elif kind < 3:
                lines.append(f"{pad}[{pad}{word(('main', 'a', 'a'))}{pad}]" + rng.choice(("", "", " ")))
            else:
                value = rng.choice((word(), word(), f'"{word((" x ", "a=b", "; c", "a" + chr(10) + "b"))}"', f"'{word((' y', 'a;b'))}'", f'"a" b "c"', f"'a'\"b\"  c ", "one \\\n  two", "x ; y"))
                lines.append(pad + word(("a", "a", "b")) + pad + rng.choice("==:") + rng.choice(("", " ", "\u3000")) + value + pad)
        s = rng.choice(("\n", "\n", "\r\n")).join(lines) + rng.choice(("", "\n"))
        for a in (s, mutated(s, "[]=:;#\"'\\ \nax0")):
            # 行の途中の ; と行頭の空白の後の ; は、本物では誤りになるか次の見出しの一部になる。単独の \r も本物は改行と見ない。
            yield {"op": "ini", "a": re.sub(r"(?m)^[ \t\u3000\r]+(?=[;#\r])", "", re.sub(r"\r(?!\n)|\\+(?=\r)", "", a)), "ss": ["a", "", "main"]}
        # 端の空白や引用符のある値は、本物が書くと元に戻らない(こちらは引用符で囲む)ので、ここには入れない。
        plain = ["a", "a b", "名前", "x\\ty\\n.", "\\\\", "z\\x0001\\x007f\\0\\a\\b\\rz", "", "k;#v=:[]\"'"]
        body = "".join(f"[{rng.choice(plain[:6])}]\n" + "".join(f"{rng.choice(plain[:6])}={rng.choice(plain)}\n" for _ in range(rng.randrange(1, 4))) for _ in range(3))
        yield {"op": "ini.print", "a": rng.choice(("", "a=1\n")) + body}


def nested_query():
    names = ["a", "b", "0", "1", "2", "10", "a b", "é", "x.y", "4294967295", "4294967296"]
    parts = ["a", "a", "b", "c", "d", "e", "f", "%C3%A9", "x+y", "0", "", "a%5Bb%5D", "]", "%zz", "%FF"]
    brackets = ["[a]", "[b]", "[0]", "[1]", "[0]", "[]", "[0]", "[1]", "[2]", "[é]", "[a&b=c]", "[%41+]", "[4294967296]", "[x]y", "[", "[1]"]
    values = ["1", "", "a+b", "%26%3d", "日本", "[x]", "a=b", "%E3%81", "%", "%4g", "x%2By"]
    for _ in range(8000):
        s = "&".join(rng.choice(parts[:rng.choice((9, 9, 9, 15))]) + string(brackets[rng.choice((0, 4)):][:rng.choice((2, 5, 5, 16))], rng.choice((0, 1, 2, 2, 7))) + rng.choice(("=" + rng.choice(values),) * 4 + ("",)) for _ in range(rng.randrange(1, 6)))
        for a in (s, mutated(s, "[]=&ab01+%4")):
            # 本物は、壊れた % の後の文字を調べずに飛ばす。名前の無い値は、最初に来たときだけ誤りにする。
            # 007 のような名前は、本物では 7 と同じ番号になる。
            a = re.sub(r"%(?=[0-9a-fA-F]?[%+])", "", re.sub(r"(^|[&\[])0+(?=\d)", r"\1", a))
            # 6 つ目の [ のすぐ後の文字は、本物では & でも名前の一部になる。
            yield {"op": "nested_query", "a": re.sub(r"\[(?=&)", "", re.sub(r"(^|&)(?==)", r"\1a", a))}
        yield {"op": "nested_query.print", "a": _json((dict, [*zip(rng.sample(names, 3), [_tree(rng.randrange(6), names, ["0", "-7", "42", "18446744073709551615"]) for _ in range(3)])]))}


def structured_fields():
    numbers = ["0", "1", "-7", "007", "1.5", "-0.25", "1.500", "0.001", "999999999999999", "1000000000000000", "999999999999.999", "1000000000000.0", "1.", "1.2345", "-", "--1", "-0"]
    values = numbers + ['"a b"', '"q\\"\\\\"', '"a\\b"', '"é"', '"open', "a", "*x/y:z", "A!#", "gzip", "?0", "?1", "?2", "?", ":aGk=:", ":aGk:", "::", ":YR==:", ":a:", ":a-_:", ":YQ=:", ":YWJj=:",
                        ":aGk", "@1659578233", "@-1", "@1.5", "@", '%"a%20%c3%a9 é"', '%"%C3"', '%"f%c3%bc%22"', '%"%ff"', '%"%4', "%a", '""', ""]
    keys = ["a", "b", "*c", "a-b_c.1", "a", "A", "1a", ""]

    def params():
        return "".join(rng.choice((";",) * 8 + ("; ", " ;")) + rng.choice(keys[:rng.choice((5, 5, 5, 8))]) + rng.choice(("", "=" + good())) for _ in range(rng.choice((0, 0, 1, 2, 3))))

    def good():
        return rng.choice(values) if rng.random() < .05 else rng.choice([v for v in values if v not in ("", "-", "?", "@") and not re.search(r"é|2$|[-.]$|open|1000|2345|-_|--|:a:|k$|C3|ff|%4$|%a|1\.5", v)])

    def member():
        if rng.random() < .3:
            return "(" + rng.choice(("", " ")) + rng.choice((" ", " ", " ", "  ", "")).join(good() + params() for _ in range(rng.randrange(4))) + rng.choice((")", " )", ")", ")", "")) + params()
        return good() + params()
    for _ in range(6000):
        pad, comma = rng.choice(("", "", "", " ", "\t")), rng.choice((", ", ",", " ,\t", ", ", ",", ", ,"))
        cases = {"item": good() + params(), "list": comma.join(member() for _ in range(rng.randrange(4))) + rng.choice(("",) * 8 + (",",)),
                 "dictionary": comma.join(rng.choice(keys[:rng.choice((5,) * 7 + (8,))]) + rng.choice((params(), "=" + member(), "=" + member())) for _ in range(rng.randrange(4)))}
        for op, s in cases.items():
            yield {"op": f"structured_fields.{op}", "a": pad + s + pad}
            yield {"op": f"structured_fields.{op}", "a": mutated(s, "();=, \t\"%:?@-.09aAé\\")}


def _rlp(depth=4):
    if depth and rng.random() < .4:
        body = b"".join(_rlp(depth - 1) for _ in range(rng.randrange(5)))
        base = 0xc0
    else:
        body = bytes(octets(rng.choice((0, 1, 1, 3, 9, 60, 300))))
        base = 0x80
        if len(body) == 1 and body[0] < 0x80:
            return body
    if len(body) < 56:
        return bytes([base + len(body)]) + body
    size = len(body).to_bytes((len(body).bit_length() + 7) // 8, "big")
    return bytes([base + 55 + len(size)]) + size + body


def _damaged(data):
    """1 か所を書き換えるか、消すか、足す。"""
    data, at = bytearray(data), rng.randrange(len(data) + 1)
    data[at:at + rng.randrange(2)] = bytes(rng.choices((0, 1, 2, 3, 5, 0x7f, 0x80, 0x81, 0xb8, 0xc0, 0xc1, 0xf8, 0xff, rng.randrange(256)), k=rng.randrange(2)))
    return [*data]


def rlp():
    def value(depth):
        kind = rng.randrange(3 if depth else 2)
        return string("ab\x00é\x7f", rng.choice((1, 3, 70))) if kind == 0 else rng.choice((0, 1, 127, 128, 255, 256, rng.randrange(2**64))) if kind == 1 else [value(depth - 1) for _ in range(rng.randrange(6))]
    for _ in range(5000):
        data = _rlp()
        yield {"op": "rlp", "p": [*data]}
        yield {"op": "rlp", "p": _damaged(data)}
        yield {"op": "rlp", "p": rng.choice(([0xb8, 0x37], [0xb8, 0x38], [0xb9, 0, 0x38], [0xbf] + [255] * 8, [0xff] + [255] * 8, [0xf8, 0x38], [0xbb, 0, 0, 1])) + octets(60)}
        yield {"op": "rlp.write", "a": json.dumps(value(4))}


def _plain(length, middle):
    """borsh と SCALE で同じ並びの値。"""
    text = string("ab é名\x00", rng.choice((3, 80))).encode()
    data = bytes(octets(rng.choice((0, 4, 80))))
    return (rng.randbytes(15) + bytes([rng.randrange(2)]) + middle[0] + length(len(text)) + text + length(len(data)) + data
            + length(len(middle[1])) + b"".join(middle[1]))


def borsh():
    def size(n):
        return n.to_bytes(4, "little")
    for _ in range(5000):
        some = rng.choice((b"\0", b"\1" + rng.randbytes(4)))
        data = _plain(size, (rng.randbytes(12) + some, [rng.randbytes(2) for _ in range(rng.randrange(4))]))
        yield {"op": "borsh", "p": [*data]}
        yield {"op": "borsh", "p": _damaged(data)}
        yield {"op": "borsh.write", "n": rng.randrange(2), "fs": [rng.uniform(-9, 9), rng.choice((0.0, -0.0, 1e300, 0.1))], "a": string("ab é", 9), "p": octets(9), "xs": [rng.randrange(2**64) for _ in range(rng.randrange(4))]}


def _compact(n):
    if n < 2**30:
        size, mode = (1, 0) if n < 64 else (2, 1) if n < 2**14 else (4, 2)
        return (n << 2 | mode).to_bytes(size, "little")
    size = max(4, (n.bit_length() + 7) // 8)
    return bytes([size - 4 << 2 | 3]) + n.to_bytes(size, "little")


def scale():
    def number():
        return rng.choice((rng.randrange(70), rng.randrange(2**14 + 9), 2**rng.randrange(1, 64) - rng.randrange(2), rng.randrange(2**64)))
    for _ in range(5000):
        # 短く書けるのに長く書いた数と、64 ビットに収まらない数も混ぜる。
        odd = rng.choice((b"\x01\0", b"\xfd\0", b"\x02\0\0\0", b"\x03\xff\xff\xff\x3f", b"\x07\1\1\1\1\0", b"\x17" + bytes([255] * 9), b"\x13" + bytes([255] * 8)))
        items = [_compact(number()) for _ in range(rng.randrange(4))] + [odd] * (rng.random() < .1)
        data = _plain(_compact, (rng.choice((b"\0", b"\1\0", b"\1\1")) + _compact(number()), items))
        yield {"op": "scale", "p": [*data]}
        yield {"op": "scale", "p": _damaged(data)}
        yield {"op": "scale.write", "n": rng.randrange(2), "a": string("ab é", 90), "p": octets(9), "xs": [number() for _ in range(rng.randrange(4))]}


def _bson(depth=3, keys=None):
    def size(n):
        return n.to_bytes(4, "little")

    def text():
        s = rng.choice(TEXTS).encode()
        return size(len(s) + 1) + s + b"\0"

    def name():
        return rng.choice(TEXTS).replace("\0", "").encode() + b"\0"
    out = b""
    for i in range(rng.randrange(5)):
        kind = rng.choice((1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 0x7f, 0xff, 3, 4, 5))
        if not depth and kind in (3, 4, 15):
            kind = 16
        data = bytes(octets(6))
        old = kind == 5 and rng.random() < .3
        body = {2: text, 13: text, 14: text, 3: lambda: _bson(depth - 1), 4: lambda: _bson(depth - 1, True), 8: lambda: bytes([rng.randrange(2)]),
                5: lambda: size(len(data) + 4) + b"\2" + size(len(data)) + data if old else size(len(data)) + bytes([rng.choice((0, 1, 3, 4, 5, 9, 128))]) + data,
                11: lambda: name() + name(), 12: lambda: text() + rng.randbytes(12)}.get(kind, lambda: rng.randbytes({1: 8, 7: 12, 9: 8, 16: 4, 17: 8, 18: 8, 19: 16}.get(kind, 0)))
        value = body()
        if kind == 15:
            inner = text() + _bson(depth - 1)
            value = size(len(inner) + 4) + inner
        key = f"{i}".encode() if keys else WORDS[(i * 5 + rng.randrange(5)) % 16].encode() if i < 3 else f"k{i}".encode()
        out += bytes([kind]) + key + b"\0" + value
    return size(len(out) + 5) + out + b"\0"


def bson():
    for _ in range(8000):
        data = _bson()
        yield {"op": "bson", "p": [*data], "a": rng.choice(WORDS)}
        bad = _damaged(data)
        if rng.random() < .7:
            bad[:4] = len(bad).to_bytes(4, "little")
        yield {"op": "bson", "p": bad}


def _wider_challenges(c, rust, blood):
    """token68 と、両端の空白、方式の名前の後の 2 つ以上の空白を、本物は読めない。"""
    return rust == "error" and ("token " in blood or re.search(r"^ |\t| {2}| $", c["a"]) is not None)


def _no_lone_comma(c, rust, blood):
    """値の無いコンマ([,] など)まで消すのは緩すぎるので、こちらでは残して JSON の誤りにする。"""
    if "error" in (rust, blood):
        return False
    kept = re.sub(r'"(?:\\.|[^"\\])*"|([\[{,:]\s*),(?=\s*[\]}])|^(\s*),(?=\s*[\]}])', lambda m: m[0] if m[0][0] == '"' else m[0][:-1] + " ", blood)
    return kept == rust


def _loose_keys(c, rust, blood):
    """本物は、= の無い行を次の行と合わせて 1 つの見出しにし、行頭の空白の後の誤りは黙って捨て、[a] の後にそのまま見出しを続けてもよいとする。"""
    lines = re.sub(r"\\[^x]", "?", c["a"]).split("\n")
    return blood == "error" and any(re.fullmatch(r"\s*[^\s;#\[=:][^=:]*|\s[^=:]*\\x.*|.*\]\s*[^\s].*", line) for line in lines)


def _blank_lines(c, rust, blood):
    """こちらは空の節の前にも空行を入れる。"""
    return blood.replace(r"\n\n", r"\n") == rust.replace(r"\n\n", r"\n")


def _wider_queries(c, rust, blood):
    """& だけの文字列は、空の文字列と同じく何も無いと読む。0 から続いていない番号は、本物では誤り、こちらでは object の名前になる。"""
    return blood == {} and not c["a"].strip("&") or rust == "error" and re.search(r'[:\[,]\{"(0|[1-9]\d*)":', blood) is not None


def _merged(c, rust, blood):
    """同じ見出しが 2 度あると、本物は書き直すときに 1 つにまとめてしまう。中身の木は同じ。"""
    (tree, data), (other, more) = rust.rsplit("[", 1), blood.rsplit("[", 1)
    return tree == other and len(data) < len(more)


SAME = {"json_comments": _no_lone_comma, "http_auth": _wider_challenges, "ini": _loose_keys, "ini.print": _blank_lines, "nested_query": _wider_queries, "bson": _merged}

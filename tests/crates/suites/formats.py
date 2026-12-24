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


def _wider_challenges(c, rust, blood):
    """token68 と、両端の空白、方式の名前の後の 2 つ以上の空白を、本物は読めない。"""
    return rust == "error" and ("token " in blood or re.search(r"^ |\t| {2}| $", c["a"]) is not None)


def _no_lone_comma(c, rust, blood):
    """値の無いコンマ([,] など)まで消すのは緩すぎるので、こちらでは残して JSON の誤りにする。"""
    if "error" in (rust, blood):
        return False
    kept = re.sub(r'"(?:\\.|[^"\\])*"|([\[{,:]\s*),(?=\s*[\]}])|^(\s*),(?=\s*[\]}])', lambda m: m[0] if m[0][0] == '"' else m[0][:-1] + " ", blood)
    return kept == rust


SAME = {"json_comments": _no_lone_comma, "http_auth": _wider_challenges}

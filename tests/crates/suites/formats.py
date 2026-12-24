"""データ形式と HTTP・メールの見出し"""
import base64
import hashlib
import json
import plistlib
import re
from datetime import datetime
from xml.etree import ElementTree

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


PLIST_TEXTS = ["", "a", "b", "key", "x<y>&z", "\"q\"", "it's", "é", "😀 b", "a\nb", "\t", "名前", "]]", "long text of words"]
PATH_KEYS = ["a", "b", "c", "price", "é", "a b", "it's", "x\ny", "0"]
PATTERNS = ["a", "a.*", ".", "[ab]+", "b$", "^a", "é|x", "(", "a{1,2}", "[.]", "\\\\.", ".b", ""]


def _document(depth=4):
    kind = rng.randrange(10 if depth else 5)
    if kind < 2:
        return rng.choice((0, 1, 2, 2.5, -1, 10, None, True, False))
    if kind < 5:
        return rng.choice(("", "a", "b", "ab", "é", "1", "x\ny", "a\rb"))
    if kind < 7:
        return [_document(depth - 1) for _ in range(rng.randrange(5))]
    return {k: _document(depth - 1) for k in sorted({*rng.sample("abc", 2), *rng.sample(PATH_KEYS, rng.randrange(3))})}


def _blank():
    return rng.choice(("", "", "", "", "", " ", "\n\t"))


def _name():
    name = rng.choice(PATH_KEYS + ["a", "b", "c"] * 3)
    if rng.random() < .7:
        return "'" + name.replace("'", "\\'").replace("\n", "\\n") + "'"
    return '"' + "".join(f"\\u{ord(c):04x}" if c == "\n" or rng.random() < .1 else c for c in name) + '"'


def _segments(depth, single=False):
    out = ""
    for _ in range(rng.choice((0, 1, 1, 1, 2, 2, 3) if single else (0, 1, 1, 2, 2, 3))):
        head = "" if single else rng.choice(("", "", "", ".."))
        if rng.random() < .5:
            out += (head or ".") + rng.choice(("a", "b", "c", "a", "b", "price", "é", "a" if single else "*", "b" if single else "*"))
        elif single:
            out += "[" + rng.choice((_name(), rng.choice(("0", "1", "-1", "3")))) + "]"
        else:
            out += f"{head}[{_blank()}" + f"{_blank()},{_blank()}".join(_selector(depth) for _ in range(rng.choice((1, 1, 1, 2, 3)))) + f"{_blank()}]"
        out += _blank() if rng.random() < .1 else ""
    return out.rstrip()


def _selector(depth):
    kind = rng.randrange(8 if depth else 5)
    if kind < 2:
        return _name()
    if kind == 2:
        return rng.choice(("*", "0", "1", "-1", "-2", "7", "9007199254740991"))
    if kind < 5:
        low, high = (rng.choice(("", "0", "1", "2", "-1", "-2", "-9", "9")) for _ in range(2))
        return f"{low}{_blank()}:{_blank()}{high}" + rng.choice(("", "", ":", ":1", ":2", ":-1", ": -2", ":0"))
    return "?" + _blank() + _condition(depth - 1)


def _condition(depth):
    kind = rng.randrange(10)
    if kind == 0:
        return rng.choice((" || ", "&&", " && ")).join(_condition(depth) for _ in range(rng.choice((2, 3))))
    if kind == 1:
        return rng.choice(("", "!")) + f"({_blank()}{_condition(depth)}{_blank()})"
    if kind < 4:
        return rng.choice(("", "", "!")) + rng.choice("@@@$") + _segments(depth)
    if kind == 4:
        return rng.choice(("", "!")) + rng.choice(("match", "search")) + f"({_operand(depth)}{_blank()},{_blank()}{json.dumps(rng.choice(PATTERNS), ensure_ascii=False)})"
    return _operand(depth) + _blank() + rng.choice(("==", "==", "!=", "<", "<=", ">", ">=")) + _blank() + _operand(depth)


def _operand(depth):
    kind = rng.randrange(8)
    if kind < 4:
        return rng.choice("@@@$") + _segments(depth, single=True)
    if kind < 6:
        return rng.choice(("1", "0", "-0", "2.5", "1e0", "10E-1", "'a'", '"b"', "'x\\ny'", "true", "false", "null", "-1", "100"))
    if kind == 6:
        return f"length({_operand(depth)})" if rng.random() < .7 else f"value({rng.choice('@@$')}{_segments(depth)})"
    return f"count({rng.choice('@@$')}{_segments(depth)})"


def jsonpath():
    for _ in range(6000):
        data = json.dumps([_document(3), _document(3)] if rng.random() < .3 else {k: _document(3) for k in "abc"}, ensure_ascii=False)
        s = "$" + _segments(2)
        yield {"op": "jsonpath", "a": s, "b": data}
        # 本物は、名前や数の途中の空白も読み飛ばす。
        yield {"op": "jsonpath", "a": mutated(re.sub(r"\s", "", s), "$@.[]()'\"*?:,!=<>&|\\u01-ab"), "b": data}


TYPES = ("null", "boolean", "string", "array", "object", "number", "integer")
REFERENCES = ("#/$defs/a", "#/$defs/b", "#/$defs/c", "#spot", "sub.json", "sub.json#/$defs/a", "sub.json#spot", "/sub.json", "#/$defs/c/$defs/a", "#/$defs/a%62", "#/%24defs/a")
SHORT_TEXTS = ("", "a", "b", "ab", "é", "1", "x\ny", "a/b", "~")


def _number():
    return rng.choice((0, 1, 2, 3, 2.0, 2.5, -1, 10, 0.1, 0.3, 1e3, 7.5, 9007199254740993, 1e20))


def _part(depth=3):
    """JSON Schema で調べる値。"""
    kind = rng.randrange(12 if depth else 7)
    if kind < 3:
        return rng.choice((None, True, False)) if rng.random() < .3 else _number()
    if kind < 7:
        return rng.choice(SHORT_TEXTS)
    if kind < 9:
        return [_part(depth - 1) for _ in range(rng.randrange(4))]
    return {k: _part(depth - 1) for k in rng.sample(("a", "b", "ab", "é", "a/b", "~"), rng.randrange(5))}


def _schema(depth):
    if depth == 0 or rng.random() < .1:
        return rng.choice((True, True, False, {}, {"type": rng.choice(TYPES)}, {"type": rng.sample(TYPES, 2)}, {"$ref": rng.choice(REFERENCES)}))
    out = {}
    for _ in range(rng.choice((1, 1, 2, 2, 3, 4))):
        out |= _keyword(depth - 1)
    return out


def _keyword(depth):
    one, some = lambda: _schema(depth), lambda: [_schema(depth) for _ in range(rng.choice((1, 2, 2, 3)))]
    named = lambda keys: {k: _schema(depth) for k in rng.sample(keys, rng.randrange(1, 4))}
    names = lambda: rng.sample(("a", "b", "ab", "a/b"), rng.randrange(3))
    count = lambda: rng.choice((0, 1, 1, 2, 2, 3, 2.0))
    return rng.choice((
        lambda: {"type": rng.choice((rng.choice(TYPES), rng.sample(TYPES, rng.randrange(1, 4))))},
        lambda: {"type": rng.choice(TYPES[2:])},
        lambda: {"enum": [_part(1) for _ in range(5)]},
        lambda: {"const": _part(1)},
        lambda: {rng.choice(("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum")): _number()},
        lambda: {"multipleOf": rng.choice((1, 2, 0.1, 0.5, 2.5, 3, 1e-3, 0.01))},
        lambda: {rng.choice(("minLength", "maxLength", "minItems", "maxItems", "minProperties", "maxProperties")): count()},
        lambda: {"pattern": rng.choice(RULES)},
        lambda: {"uniqueItems": rng.random() < .8},
        lambda: {"required": names()},
        lambda: {"dependentRequired": {k: names() for k in names()}},
        lambda: {"dependencies": {k: rng.choice((names, one))() for k in names()}},
        lambda: {"properties": named(("a", "b", "ab", "é", "a/b", "~"))} | rng.choice(({}, {"additionalProperties": one()}, {"additionalProperties": False})),
        lambda: {"patternProperties": named(RULES)} | rng.choice(({}, {"additionalProperties": one()})),
        lambda: {"propertyNames": one()},
        lambda: rng.choice(({}, {"prefixItems": some()})) | {"items": one()},
        lambda: {"prefixItems": some()},
        lambda: {"contains": one()} | rng.choice(({}, {"minContains": count()}, {"maxContains": count()})),
        # 両方あると、本物は contains の中の節と、それを書いた節を取り違えるので、参照されない所に置く。
        lambda: {"allOf": [{"contains": {"type": rng.choice(TYPES)}, "minContains": count(), "maxContains": count()}]},
        lambda: {rng.choice(("allOf", "anyOf", "oneOf")): some()},
        lambda: {rng.choice(("allOf", "anyOf", "oneOf")): some(), "unevaluatedProperties": False},
        lambda: {"not": one()},
        lambda: {"if": one()} | rng.choice(({}, {"then": one()}, {"else": one()}, {"then": one(), "else": one()})),
        lambda: {"dependentSchemas": named(("a", "b", "ab"))},
        # 本物は入れ物の誤りとだけ言うので、参照の先の規則が破られたとは分からない。
        lambda: {rng.choice(("unevaluatedProperties", "unevaluatedItems")): rng.choice((False, False, _without(one(), "$ref", "$dynamicRef")))},
        lambda: {"$ref": rng.choice(REFERENCES)},
        lambda: {rng.choice(("items", "additionalProperties")): {"$ref": "#"}},
        lambda: {"$dynamicRef": rng.choice(("#node", "#node", "#spot", "#/$defs/a", "sub.json#node"))},
        lambda: {rng.choice(("title", "format", "$comment", "contentEncoding", "unknown")): "x", "default": _part(1), "examples": []},
    ))()


# 先読みなどのある式では、本物は \w が日本語などにも合うままなので、一緒には使わない。
RULES = ("a", "^a", "b$", "^.$", "\\d", "\\w", "^\\W+$", "\\s", "[\\d~]", "é|/", "^(?=.*a).*b", "^(?!a)", "(.)\\1", "[^\\w]", "^[\\S\\d]+$", "[^\\S]", "^(?!1)[\\D1]", "^(?=.*[\\D]).$", "")


def _spoil(rule):
    """$defs のほかの、どこか 1 か所の値を取りかえる。"""
    while True:
        key = rng.choice([k for k in rule if k[:1] != "$"] or [*rule] if isinstance(rule, dict) else range(len(rule)))
        if not (isinstance(rule[key], (dict, list)) and rule[key]) or rng.random() < .2:
            rule[key] = rng.choice((None, -1, 1.5, 0, [], [1], ["a", "a"], "x", "type", {}, {"a": 1}, True, -0.0, 1e300))
            return
        rule = rule[key]


def _without(rule, *unwanted):
    if isinstance(rule, list):
        return [_without(x, *unwanted) for x in rule]
    return {k: _without(v, *unwanted) for k, v in rule.items() if k not in unwanted} if isinstance(rule, dict) else rule


def _pointing(rule, table):
    """$ref などの行き先を、表に従って付け替える。"""
    if isinstance(rule, list):
        return [_pointing(x, table) for x in rule]
    return {k: table.get(v, v) if k in ("$ref", "$dynamicRef") else _pointing(v, table) for k, v in rule.items()} if isinstance(rule, dict) else rule


def json_schema():
    # sub.json の中からは、その外にある節を # で指せない。使われない所の切れた参照は、Blood 側だけが見つける。
    inner = {x: "#/$defs/a" for x in ("#/$defs/b", "#/$defs/c", "#/$defs/c/$defs/a", "#/$defs/a%62")}
    outer = {x: "root.json" + x for x in ("#", *REFERENCES) if x[0] == "#"} | {"#spot": "root.json#/$defs/b"}
    for _ in range(6000):
        rule = _schema(3)
        rule = rule if isinstance(rule, dict) else {"allOf": [rule]}
        defs = {"a": _schema(2), "ab": _schema(1), "b": {"$anchor": "spot"} | _keyword(2)}
        sub = _pointing({"$id": "sub.json", "$defs": {"a": _schema(1)}, "$anchor": "spot"} | _keyword(1), inner)
        kind = rng.randrange(4)
        if kind < 2:
            # 本物は、$anchor のある所を文書の根と同じ場所とみなすので、根への参照とは混ぜない。
            rule, defs, sub = (_pointing(x, dict.fromkeys(("#", "#node", "sub.json#node"), "#spot")) for x in (rule, defs, sub))
        else:
            # 本物は、$dynamicRef で外の文書に出ても、その中の # を元の文書で読むので、文書の名前から書く。
            rule, defs = (_pointing(x, outer) for x in (rule, defs))
            rule |= {"$id": "http://localhost/root.json", "$dynamicAnchor": "node"}
            sub["$dynamicAnchor"] = "node"
        # 参照が回っている所に unevaluated… があると、本物はスタックを使い果たして落ちる。
        if kind == 0:
            defs, sub = (_without(x, "$ref", "$dynamicRef") for x in (defs, sub))
        else:
            rule, defs, sub = (_without(x, "unevaluatedItems", "unevaluatedProperties") for x in (rule, defs, sub))
        if rng.random() < .1:
            _spoil(rule or {"type": None})
        if rng.random() < .03:
            rule["$ref"] = rng.choice(("#/$defs/no", "#no", "no.json", "http://localhost/no", "#/$defs", "#/$defs/a/", "#/$defs/~2", "sub.json#/$defs/b", "%", "#%ff"))
        yield {"op": "json_schema", "a": json.dumps(rule | {"$defs": defs | {"c": sub}}, ensure_ascii=False), "ss": [json.dumps(_part(), ensure_ascii=False) for _ in range(4)]}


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
            # 6 つ目の [ のすぐ後の文字は、本物では & や = でも名前の一部になる。
            yield {"op": "nested_query", "a": re.sub(r"((?:\[[^\[&]*){5}\[)(?=[&=])", r"\1x", re.sub(r"(^|&)(?==)", r"\1a", a))}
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


def _whole(line):
    """引用符が閉じていて、UTF-8 で書いてある Content-Disposition か。本物は filename* の後の filename を読まない。"""
    try:
        return b"*=" not in line.rpartition(b"filename=")[0] and bool(re.fullmatch(r'(?i)disposition: form-data(; +([\w*]+=("(\\.|[^"\\])*"|[^\s;"]*))?)*(; name="open)?\s*', line.decode()))
    except UnicodeDecodeError:
        return False


def multipart():
    params = ['name="a"', 'name="a"', "name=b", 'name="q\\"q"', 'name="é名"', ' filename="C:\\x\\y.txt"', 'filename="a;b.txt"', "filename=x.png", "filename*=utf-8''x", 'filename=""', 'x="name=z"', "", 'name="%22"']
    kinds = ["text/plain", "text/plain; charset=shift_jis", "text/plain;charset=UTF-8", "image/png", "application/octet-stream", "x"]
    for _ in range(4000):
        mark = rng.choice(("b", "----WebKitFormBoundaryA1", "x'y"))
        data = rng.choice((b"", b"", b"preamble\r\n"))
        for _ in range(rng.randrange(4)):
            head = [rng.choice(("Content-Disposition", "content-disposition")) + ": form-data; " + "; ".join(rng.choice(params) for _ in range(rng.randrange(1, 4))) + rng.choice(("",) * 9 + ('; name="open',))]
            head += [f"Content-Type: {rng.choice(kinds)}"] * (rng.random() < .5) + rng.choice(([], [], [], ["X-Y:  z "], ["bad header: 1"], ["none"], [": x"]))
            body = rng.choice((b"", b"value", "日本 é".encode(), "表示".encode("shift_jis"), b"\r\n--\r\n", b"\xef\xbb\xbfx", b"\r\n-" + mark.encode(), bytes(octets(9))))
            data += f"--{mark}{rng.choice(('', '', ' ', chr(9)))}\r\n".encode() + "\r\n".join(head).encode() + b"\r\n\r\n" + body + b"\r\n"
        data += rng.choice((f"--{mark}--", f"--{mark}--\r\n", f"--{mark}-- x")).encode()
        for p in ([*data], _damaged(data), [*data[:rng.randrange(len(data))]]):
            # 本物は最初の境界を行の途中でも認めるが、RFC 2046 では行の頭にしか置けない。
            # また、壊れた Content-Disposition では、引用符の中の filename= も拾い、UTF-8 でない名前は捨てる。
            lines = re.findall(rb"(?i)disposition.*", bytes(p))
            if re.match(rb"(?s)(?:|(?:(?!--%b).)*\r\n)--%b|(?!.*--%b)" % ((mark.encode(),) * 3), bytes(p)) and all(map(_whole, lines)):
                yield {"op": "multipart", "a": mark, "p": p}
        yield {"op": "multipart.boundary", "a": rng.choice(("multipart/form-data", "Multipart/Form-Data", "multipart/mixed", "text")) + rng.choice(("; ", ";")) + rng.choice(("boundary=b", 'boundary="a b"', "charset=x; Boundary=--c", "", "x"))}


MAIL_TEXTS = ["Hello", "a  b", "=?utf-8?B?44GT44KT?=", "=?UTF-8?q?caf=C3=A9_x?=", "=?iso-2022-jp?B?GyRCRnxLXBsoQg==?=", "x =?utf-8?b?w6k=?= =?utf-8?b?w6k=?= y", "=?utf-8?Q?a?= b", "=?x-none?Q?a?=", "=?utf-8?X?a?=", "é名", "1 =? 2 ?= 3", "", "a: b"]


def _param(name):
    """普通の値、文字コード付きの値、分けて書いた値のどれか。"""
    text = rng.choice(("a.txt", "é 名.txt", "it's; x", 'say "x"', "100%", ""))
    kind = rng.randrange(5)
    if kind < 2:
        return [name + rng.choice(("=", " = ")) + (text if re.fullmatch(r"[a-z.]+", text) and kind else '"' + text.replace('"', '\\"') + '"')]
    coded = "".join(chr(b) if chr(b).isalnum() and b < 128 else f"%{b:02X}" for b in text.encode())
    if kind == 2:
        return [f"{name}*=utf-8'{rng.choice(('', 'en'))}'{coded}"]
    if kind == 3:
        return [f'{name}*{i}="{x}"' for i, x in enumerate(("ab", " c;d", "é"))]
    cut = rng.randrange(len(coded) + 1) // 3 * 3
    return [f"{name}*0*=UTF-8''{coded[:cut] if '%' in coded else ''}", f"{name}*1*={coded[cut:] if '%' in coded else coded}", f'{name}*2="%41 z"']


def _content(name, value, params):
    pieces = [x for p in params for x in _param(p)]
    rng.shuffle(pieces)
    return f"{name}: " + rng.choice(("; ", ";", ";\n ")).join([value, *pieces])


def _message(depth=3, digest=False):
    """改行が \\n のメール。行ごとに分けて、後で \\r\\n に変える。"""
    head = [rng.choice(("Subject: ", "subject:", "X-A:  ", "To:")) + rng.choice(MAIL_TEXTS) + rng.choice(("", "", "\n " + rng.choice(MAIL_TEXTS[:7]))) for _ in range(rng.randrange(3))]
    if rng.random() < .4:
        head.append(_content("Content-Disposition", rng.choice(("attachment", "Inline", "form-data", "x")), ["filename"] * rng.randrange(2) + ["size"] * rng.randrange(2)))
    if depth and rng.random() < .5:
        mark = f"{'zyx='[depth]}{rng.randrange(9)}"
        kind = rng.choice(("mixed", "Alternative", "digest"))
        head.append(f'Content-Type: multipart/{kind}; boundary="{mark}"')
        parts = [_message(depth - 1, kind == "digest") for _ in range(rng.randrange(1, 4))]
        body = rng.choice(("", "pre\namble\n")) + "".join(f"--{mark}{rng.choice(('', ' '))}\n{p}\n" for p in parts) + rng.choice((f"--{mark}--", f"--{mark}--\nepilogue\n", f"--{mark}-- \n", ""))
    else:
        body = rng.choice(("", "plain\ntext\n", "caf\u00e9 名\n", "a=E9=\nb =\t\n", "=C3=A9=3D=\n x", "w6k=", "w6 nDqQ==\n", "YQ==YWI=", "YQ!=", "Y", "-- not a mark\n--\n", "\x01\x7f"))
        charset = rng.choice(("", "", "; charset=utf-8", '; Charset="ISO-8859-1"', "; charset=shift_jis", "; charset=x-none"))
        head += [f"Content-Type: {rng.choice(('text/plain', 'Text/HTML'))}{charset}"] * (rng.random() < .7)
        # 本物は quoted-printable の中の ASCII でないバイトを捨て、行末の == を読まない。
        plain = body.isprintable() and body.isascii() or body.startswith(("plain", "a=E9", "=C3", "--"))
        coding = rng.choice(("base64", "Base64", "7bit", "8bit", "x") + ("quoted-printable", "Quoted-Printable") * plain)
        head += [f"Content-Transfer-Encoding: {coding}"] * (rng.random() < .7)
    rng.shuffle(head)
    return "\n".join(head) + "\n" * bool(head) + "\n" + body


def mail():
    for _ in range(6000):
        message = _message()
        # 本物は quoted-printable の改行を \r\n にそろえる。
        if "uoted-" in message or rng.random() < .5:
            message = message.replace("\n", "\r\n")
        if rng.random() < .1:
            message = rng.choice((" x\n", "no colon\n", "\r", "a\n b: c\n", "X: \xe9\xa0\xe9\n")) + message
        yield {"op": "mail", "p": [*message.encode("latin1" if max(message, default="") < "\u0100" else "utf-8")]}

    def number(most):
        return rng.choice(("0", "00", "1", "9", "09", str(most), str(most + 1), str(rng.randrange(1, most + 1)), str(rng.randrange(1, most + 1))))
    for _ in range(8000):
        zone = rng.choice(("+0000", "-0600", "+0930", "GMT", "edt", "PST", "UT", "Z", "+900", "-0130 (comment)", "XYZ", "+0000 (a (b) c)"))
        clock = f"{rng.randrange(24):02}:{rng.randrange(60):02}" + rng.choice(("", f":{rng.randrange(61):02}"))
        # 本物は無い日付も計算し、1970 年より前を読まない。
        s = rng.choice(("", "Fri, ", "Mon ")) + f"{number(27)} {rng.choice(('Jan', 'feb', 'MAR', 'April', 'May', 'Nov', 'December', 'Xyz'))} {rng.choice(('1997', '2024', '1970', '2100', '99', '05', '3000'))} {clock} {zone}"
        yield {"op": "mail.date", "a": s}
    names = ["", "", "Ann ", '"Ann B" ', '"a, b" ', '"say \\"x\\"" ', "=?utf-8?B?44GT44KT?= ", "=?utf-8?Q?Doe,_J?= x ", "J. R. ", "名前 ", "(note) Ann "]
    for _ in range(8000):
        def one():
            name = rng.choice(names)
            address = rng.choice(("a@b.c", "a.b+c@例え.jp", "x@y", "no-at") if rng.random() < .1 else ("a@b.c", "a.b+c@例え.jp", "x@y"))
            return name + f"<{address}>" + rng.choice(("", "", " ", " (c)")) if name or rng.random() < .3 else address + rng.choice(("", "", " (Ann \\) B)"))
        items = [rng.choice(("Team", '"My team"', "=?utf-8?B?44GT44KT?= ")) + ": " + ", ".join(one() for _ in range(rng.randrange(3))) + ";" if rng.random() < .15 else one() + "," for _ in range(rng.randrange(1, 5))]
        s = (" " if "=?" in str(items) else rng.choice((" ", ""))).join(items)
        for a in (s[:-1] if s.endswith(",") else s, mutated(s, "<>@,;:\" a")):
            # 空の要素は RFC 5322 の obs-addr-list では読み飛ばすが、本物は誤りにする。名前の途中の引用符と二重の : は、本物ではただの文字になる。
            # 本物は < > の内側の空白を残し、( ) が入れ子になることを知らない。
            quotes = r'([^"]|(^|(?<=[,:;])|(?<=[,:;] ))"(?! )(\\.|[^"\\])*(?<! )"(?=\s*[,:<(]|$))*'
            if (a in s or "=?" not in a) and re.fullmatch(quotes, a) and not re.search(r"(^|[,:;])\s*[,;:]|[,:]$|<\s|\s>|\([^)]*\(", a):
                yield {"op": "mail.addresses", "a": a}


def iri():
    hosts = ["a", "example.com", "EXAMPLE.com", "127.0.0.1", "[::1]", "[2001:DB8::7:1.2.3.4]", "[v1F.a:b]", "例え.jp", "%E4%BE%8B.jp", "a%2Db%41", "", "[1::2::3]", "[1:2]", "[v.a]", "a b"]
    parts = ["a", "b", "A", ".", "..", "", "%2e", ".%2E", "a:b", "é", "%c3%a9", "%41", "%7e", "%2F", "%E3%81%82", "%E3%81", "%ff", "@", "...", "~", "\u200f"]
    odd = ["%", "%4", "a b", "\\", "[", "\ue000", "\ufdd0", "|"]

    def path(rooted):
        s = "/".join(rng.choice(parts[:rng.choice((6, 21))]) for _ in range(rng.randrange(7)))
        return "/" + s if rooted else s

    def address(schemes):
        s = rng.choice(schemes)
        hosted = rng.random() < .6
        if hosted:
            s += "//" + rng.choice(("", "", "", "u@", "U:p%41%c3%a9@")) + rng.choice(hosts[:rng.choice((7, 10, 15))]) + rng.choice(("", "", ":80", ":"))
        s += rng.choice(("", path(hosted or rng.random() < .5)))
        s += rng.choice(("", "", "?" + rng.choice(("", "a=b&c=/?", "%7E%2f\ue000", "é")))) + rng.choice(("", "", "#" + rng.choice(("", "x%41?/", "é"))))
        return s if rng.random() < .97 else s + rng.choice(odd)
    schemes = ["http:", "Http:", "x:", "a+b-1.c:"]
    for _ in range(6000):
        a, base, b = address(schemes + ["", "", "1:"]), address(schemes), address(["", "", "", "", "y:"])
        yield {"op": "iri", "a": a}
        yield {"op": "iri", "a": mutated(a, ":/?#[]@%a")}
        yield {"op": "iri.resolve", "a": base, "b": b}
        yield {"op": "iri.resolve", "a": a, "b": b}
        for n in range(2):
            yield {"op": "iri.normalize", "a": base, "n": n}
            yield {"op": "iri.normalize", "a": a, "n": n}


RON_NUMBERS = ["0", "1", "-1", "+7", "007", "1_000", "1_", "_1", "0xfF", "0b101", "0o17", "-0x10", "0b12", "0x", "255u8", "256u8", "-1u8", "-0u8", "-128i8", "-129i8", "7i64", "18446744073709551615", "18446744073709551616", "-9223372036854775808",
               "-9223372036854775809", "1.5", ".5", "1.", "-.25", "1e3", "1e-7", "2.5E+2", "1._5", "1.5_0", "0.1f32", "1f32", "3f64", "16777217f32", "1.5u8", "inf", "-inf", "+NaN", "NaNf32", "-inff64", "1.2.3", "1e", "1x", "b'a'", "b'\\xff'", "b'é'", "b'\\''", "0.1", "1e400"]
RON_TEXTS = ['""', '"a b"', '"é日"', '"\\n\\t\\\\\\"\\\'\\0"', '"\\x41\\u{65e5}"', '"\\xe6\\x97\\xa5"', 'r"a\\b"', 'r#"a"b"#', '"a\\\n   b"', '"two\nlines"', "'a'", "'\\''", "'é'", "'\\u{1F600}'", 'b"ab\\xff\\n"', 'br#"x"y"#', 'b"\\u{41}"',
             '"\\xff"', '"\\u{d800}"', '"\\q"', "'ab'", "''", '"open', 'r#"open"', 'b"\\u{e9}"', 'b"é"']


def _ron(depth=3):
    if not depth or rng.random() < .5:
        good = rng.random() < .97
        return rng.choice((rng.choice(RON_NUMBERS if not good else [x for x in RON_NUMBERS if re.fullmatch(r"[-+]?(\d[\d_]*(\.\d*)?|\.\d+)([eE][-+]?\d+)?|0[xob][1-9a-fF]+|-?inf|b'a'|0\.1f32", x) and x != "0b12"]),
                           rng.choice(RON_TEXTS if not good else RON_TEXTS[:17]), rng.choice(("true", "false", "()", "None", "Red", "r#type", "r#a-b", "名", "truest", "_x"))))

    def items(make):
        gap = rng.choice(("", " ", "\n  ", " /* a /* b */ */ ", "// c\n"))
        many = [make() for _ in range(rng.randrange(4))]
        return (gap + ("," + gap).join(many) + rng.choice(("", "", "", ","))) * bool(many)
    kind = rng.randrange(6)
    if kind == 0:
        return f"[{items(lambda: _ron(depth - 1))}]"
    if kind == 1:
        return f"{{{items(lambda: _ron(0) + rng.choice((':', ' : ')) + _ron(depth - 1))}}}"
    if kind == 2:
        return f"Some({rng.choice(('', ' '))}{_ron(depth - 1)}{rng.choice(('', '', ','))})"
    name = rng.choice(("", "", "Foo", "Foo ", "r#a.b"))
    if kind == 3:
        return name + f"({items(lambda: _ron(depth - 1))})"
    return name + f"({items(lambda: rng.choice(('a', 'b', 'type', 'r#x-y', 'Some')) + rng.choice((':', ': ', ' :')) + _ron(depth - 1))})"


def _plain_ron(depth=3):
    kind = rng.randrange(4) if depth else 3
    if kind == 0:
        return "[" + ",".join(_plain_ron(depth - 1) for _ in range(rng.randrange(4))) + "]"
    if kind == 1:
        return "{" + ",".join(f"{x}:{_plain_ron(depth - 1)}" for x in rng.sample(['"a"', "1", "'b'", "None", "()", "2.5", "[1,2]"], rng.randrange(4))) + "}"
    if kind == 2:
        return f"Some({_plain_ron(depth - 1)})"
    return rng.choice(("1", "-7", "1.0", "0.25", "1e300", "18446744073709551615", "inf", "-inf", "NaN", '"a\\"b\\\\"', '"é\\n\\t\\0"', "'\\''", "'x'", "true", "()", "None", 'b"a\\xff\\\\"'))


def ron():
    heads = ["#![enable(implicit_some)]\n", '#![type = "a::B"]', "#![enable(unwrap_newtypes, unwrap_variant_newtypes,)] #![schema=\"x\"]", "#![enable(x)]", "#![a]", "#![enable()]", "#"]
    for _ in range(7000):
        s = _ron(4)
        for a in (rng.choice(("", " ", "// x\n")) + s, mutated(s, "()[]{},:\"'#r1 a.")):
            # 1..2 のような範囲は移植していない。本物は、間に空白のある ( ) だけを、() ではなく空の組と読む。
            if ".." not in a:
                yield {"op": "ron", "a": re.sub(r"\((\s|//.*\n)+\)", "()", a)}
        yield {"op": "ron.print", "a": _plain_ron()}
    for n in range(300):
        yield {"op": "ron", "a": rng.choice(heads) + _ron(1)}
        # 本物は、Some( より [ や ( を 2 倍深く数えて 128 で止める。
        depth = rng.choice((60, 63, 129, 200))
        opening, closing = rng.choice((("[", "]"), ("Some(", ")"), ("(", ")"), ("{1:", "}"), ("(a:", ")")))
        yield {"op": "ron", "a": opening * depth + "1" + closing * depth}


def _plist(depth=3, uid=True):
    kind = rng.randrange(12 if depth else 8)
    if kind == 0:
        return rng.random() < .5
    if kind < 3:
        return rng.choice((0, 1, -1, 255, 256, 65535, 65536, 2**32 - 1, 2**32, -2**63, 2**63 - 1, 2**63, 2**64 - 1, rng.randrange(-2**40, 2**40)))
    if kind == 3:
        return rng.choice((0.0, -0.0, 1.0, 0.5, -2.75, 0.1, 1e15, 123456.789, float("inf"), float("nan")))
    if kind == 4:
        return bytes(octets(rng.choice((3, 20, 120))))
    if kind == 5:
        return datetime(rng.choice((1, 1583, 1700, 1970, 2001, 2024, 9999)), rng.randrange(1, 13), rng.randrange(1, 29), rng.randrange(24), rng.randrange(60), rng.randrange(60))
    if kind == 6 and uid:
        return plistlib.UID(rng.choice((0, 1, 255, 256, 70000, 2**32, 2**64 - 1)))
    if kind < 8:
        return rng.choice(PLIST_TEXTS) * rng.choice((1, 1, 1, 6))
    if kind < 10:
        return [_plist(depth - 1, uid) for _ in range(rng.choice((0, 1, 2, 3, 3, 17)))]
    return {rng.choice(PLIST_TEXTS): _plist(depth - 1, uid) for _ in range(rng.choice((0, 1, 2, 3, 16)))}


def _plist_text(s):
    out = ""
    for ch in s:
        k = rng.randrange(12)
        if ch in "&<" or k == 0:
            out += rng.choice((f"&#{ord(ch)};", f"&#x{ord(ch):x};", {"&": "&amp;", "<": "&lt;"}.get(ch, "&#065;")))
        elif k == 1 and ch != "]":
            out += f"<![CDATA[{ch}]]>"
        else:
            out += rng.choice(("<!-- x -->", "")) + ch if k == 2 else "&gt;" if ch == ">" else ch
    return out


def _plist_xml(v):
    gap = rng.choice(("", "", "\n\t", " ", "<!--c-->", "<?p i?>"))
    if isinstance(v, bool):
        return gap + rng.choice((f"<{str(v).lower()}/>", f"<{str(v).lower()} />", f"<{str(v).lower()}></{str(v).lower()}>"))
    if isinstance(v, int):
        return gap + f"<integer>{rng.choice((v, v, v, f'+{v}', hex(v), f' {v}', f'{v}0', '', '-0', '0x', '0xfG', '1.5'))}</integer>"
    if isinstance(v, float):
        return gap + f"<real>{rng.choice((v, v, v, '1', '-3e4', '+1.5E-3', '.5', '2.', '1e400', '0x10', '1_0', ' 1', 'nan', '-Infinity', 'INF', 'e5'))}</real>"
    if isinstance(v, bytes):
        text = base64.b64encode(v).decode()
        cut = rng.randrange(len(text) + 1)
        return gap + f"<data>{text[:cut]}{rng.choice((chr(10), ' ', chr(9), '', '=', 'é'))}{text[cut:]}</data>"
    if isinstance(v, datetime):
        text = v.isoformat() + rng.choice(("Z", "Z", "Z", "Z", "+09:00", "-01:30", ".5Z", ".25Z", "", "z"))
        return gap + f"<date>{mutated(text, '0123456789-:TZ') if rng.random() < .1 else text}</date>"
    if isinstance(v, str):
        return gap + (f"<string>{_plist_text(v)}</string>" if v or rng.random() < .5 else "<string/>")
    if isinstance(v, list):
        return gap + (f"<array>{''.join(map(_plist_xml, v))}{gap}</array>" if v or rng.random() < .5 else "<array/>")
    body = "".join(f"{gap}<key>{_plist_text(k)}</key>{_plist_xml(x)}" for k, x in v.items())
    return gap + (f"<dict>{body}{gap}</dict>" if v or rng.random() < .5 else "<dict/>")


def plist():
    head = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
    for _ in range(4000):
        data = plistlib.dumps(_plist(), fmt=plistlib.FMT_BINARY, sort_keys=False)
        yield {"op": "plist", "p": [*data]}
        yield {"op": "plist", "p": _damaged(data)}
        s = rng.choice(("", head)) + f'<plist version="1.0">{_plist_xml(_plist(uid=False))}</plist>' + rng.choice(("", "\n", "<!-- end -->"))
        yield {"op": "plist", "p": [*s.encode()]}
        yield {"op": "plist", "p": [*mutated(s, "<>/&;a1 \n\"=").encode()]}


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


def _picked(case, rust, blood):
    """段の中の選び方が複数あるとき、本物は値ごとではなく選び方ごとに並べる。空の count を 0 とせず、条件の中の @[?…] は @ 自身を調べ、引数の種類を見ない。"""
    path = case["a"]
    if blood == "error":
        return re.search(r"(length|match|search)\(", path)
    return "," in path and sorted(rust.split("\n")) == sorted(blood.split("\n")) or "count(" in path or re.search(r"@\s*(\.\.)?\[[^\]]*\?", path)


def _apple(case, rust, blood):
    """XML の外では何が続いても、閉じ忘れても、日付の T が何であっても、本物は見逃す。XML に書けない制御文字は、本物はそのまま書く。"""
    data = bytes(case["p"])
    if blood == "error":
        try:
            ElementTree.fromstring(data)
        except ElementTree.ParseError:
            return not data.startswith(b"bplist00")
        return re.search(rb"<date>\d{4}-\d\d-\d\d[^T]", data)
    if re.search(r"\\u00[01]|\\[bf]", rust):
        rust = re.sub(r'"<\?xml .*</plist>"', "error", rust)
    # 小数の桁の書き方は問わない。日付は、本物がナノ秒までに丸めるので、書き直したバイト列では比べない。
    rust, blood = (re.sub(r"<real>([^<]*)</real>", lambda m: repr(float(m[1])), x) for x in (rust, blood))
    return rust == blood or b"3" in data and rust.rsplit("[", 1)[0] == blood.rsplit("[", 1)[0]


def _placed(case, rust, blood):
    """本物の言う規則の場所は、$id や $anchor のある所から数えるので、文書の根からの場所の終わりだけになる。
    unevaluated… の誤りは入れ物ごとにまとめ、同じ誤りを何度も言うことがある。参照が同じ値のまま回っていれば、Blood 側は答えない。
    allOf の節が破られていると、本物はその節の見たものを、見ていないとも言う。"""
    rust, blood = (x.strip('"').split('""') for x in (rust, blood))
    if len(rust) != len(blood):
        return False
    for theirs, ours in zip(rust, blood):
        if ours.startswith("loop") and re.search(r'"\$(ref|dynamicRef)"', case["a"]):
            continue
        (valid, *theirs), (expected, *ours) = theirs.split("\\n"), ours.split("\\n")
        theirs, ours = {_broken(x) for x in theirs if x}, {_broken(x) for x in ours if x}
        same = lambda x, y: (x[0], x[2]) == (y[0], y[2]) and y[1].endswith(x[1])
        # additionalProperties: false のそばの required は、あっても許されない名前を、ないと言う。
        theirs -= {x for x in theirs if x[2] and (f"{x[0]}/{x[2].replace('/', '~1')}", x[1][:-8] + "additionalProperties", "") in theirs}
        theirs -= {x for x in theirs if len(ours) > 0 and "/unevaluated" in x[1] and not any(same(x, y) for y in ours)}
        if valid != expected or not all(any(same(x, y) for y in ours) for x in theirs) or not all(any(same(x, y) for x in theirs) for y in ours):
            return False
    return True


def _broken(line):
    at, rule, missing = line.rsplit(" ", 2)
    if m := re.match("(.*?/unevaluated(Items|Properties))", rule):
        return "", m[1], ""
    return at, re.sub("(/contains)?/(contains|minContains|maxContains)$", "/contains", rule), missing


SAME = {"json_comments": _no_lone_comma, "http_auth": _wider_challenges, "ini": _loose_keys, "ini.print": _blank_lines, "nested_query": _wider_queries, "bson": _merged, "jsonpath": _picked, "plist": _apple, "json_schema": _placed}

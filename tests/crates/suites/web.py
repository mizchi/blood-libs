"""CSS・問い合わせ言語・シンボル名"""
import json
import re

from cases import mutated, rng, string

BASIC = "bceuaslxnihtmyojfdzpv"
NAMES = ["core", "fmt", "a", "Vec", "x1", "_y", "9z", "", "std", "alloc", "Iterator", "next"]
CODED = ["u8abc_lsa", "u7bcher_kva", "u9mnchen_3ya", "u30____7hkackfecea1cbdathfdh9hlq6y", "u4_zzz", "u6maana", "u3a_b", "u2zz", "u9_99999999"]


def _base62(n):
    if n == 0:
        return "_"
    n, out = n - 1, ""
    while True:
        out = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"[n % 62] + out
        n //= 62
        if n == 0:
            return out + "_"


class _Symbol:
    """Rust の新しい名前を文法どおりに作る。参照(B)は、それまでに書いた同じ種類の場所を指す。"""

    def __init__(self):
        self.s, self.seen = "", {"path": [], "kind": [], "constant": []}

    def put(self, s):
        self.s += s

    def back(self, sort):
        if self.seen[sort] and rng.random() < .15:
            self.put("B" + _base62(rng.choice(self.seen[sort])))
            return True
        self.seen[sort].append(len(self.s))
        return False

    def optional(self, tag):
        if rng.random() < .2:
            self.put(tag + _base62(rng.choice((0, 0, 1, rng.randrange(9999)))))

    def ident(self):
        self.optional("s")
        if rng.random() < .1:
            return self.put(rng.choice(CODED))
        name = rng.choice(NAMES)
        self.put(f"{len(name)}{'_' if name[:1].isdigit() or name[:1] == '_' else ''}{name}")

    def path(self, d=0):
        if self.back("path"):
            return
        k = rng.random() if d < 5 else 0
        if k < .3:
            self.put("C")
            self.ident()
        elif k < .7:
            self.put("N" + rng.choice("vtCSvtmX"))
            self.path(d + 1)
            self.ident()
        elif k < .8:
            self.put("I")
            self.path(d + 1)
            self.arguments(d + 1)
        else:
            k = rng.choice("MXY")
            self.put(k)
            if k != "Y":
                self.optional("s")
                self.path(d + 1)
            self.kind(d + 1)
            if k != "M":
                self.path(d + 1)

    def arguments(self, d):
        for _ in range(rng.randrange(4)):
            k = rng.random()
            if k < .15:
                self.put("L" + _base62(rng.randrange(3)))
            elif k < .4:
                self.put("K")
                self.constant(d)
            else:
                self.kind(d)
        self.put("E")

    def kind(self, d=0):
        if d > 6 or rng.random() < .3:
            return self.put(rng.choice(BASIC))
        if self.back("kind"):
            return
        k = rng.choice("RQPOASTFDCNWw")
        if k in "CN":
            return self.path(d + 1)
        self.put(k)
        if k in "RQ":
            if rng.random() < .3:
                self.put("L" + _base62(rng.randrange(3)))
            self.kind(d + 1)
        elif k in "POSw":
            self.kind(d + 1)
        elif k == "A":
            self.kind(d + 1)
            self.constant(d + 1)
        elif k == "T":
            for _ in range(rng.randrange(4)):
                self.kind(d + 1)
            self.put("E")
        elif k == "F":
            self.optional("G")
            self.put(rng.choice(("", "", "U")) + rng.choice(("", "", "KC", "K15rust_intrinsic")))
            for _ in range(rng.randrange(4)):
                self.kind(d + 1)
            self.put("E")
            self.put("u") if rng.random() < .4 else self.kind(d + 1)
        elif k == "D":
            self.optional("G")
            for _ in range(rng.randrange(1, 3)):
                if rng.random() < .5:
                    self.put("I")
                    self.path(d + 1)
                    self.arguments(d + 1)
                else:
                    self.path(d + 1)
                for _ in range(rng.randrange(3)):
                    self.put("p4Item")
                    self.kind(d + 1)
            self.put("EL" + _base62(rng.randrange(2)))
        else:
            self.kind(d + 1)
            self.pattern(d + 1)

    def pattern(self, d):
        k = rng.choice("RNO" if d < 6 else "RN")
        self.put(k)
        if k == "R":
            self.constant(d)
            self.constant(d)
        elif k == "O":
            for _ in range(rng.randrange(1, 3)):
                self.pattern(d + 1)
            self.put("E")

    def constant(self, d=0):
        if self.back("constant"):
            return
        k = rng.choice("phhajnobce" if d > 6 else "phajnobceRQATVe")
        self.put(k)
        if k in "hajno":
            self.put((rng.choice(("", "n")) if k in "an" else "") + rng.choice(("0", "7b", "ffffffffffffffff", "123456789abcdef01", "")) + "_")
        elif k == "b":
            self.put(rng.choice(("0_", "1_", "1_", "2_")))
        elif k == "c":
            self.put(rng.choice(("61", "27", "22", "a", "5c", "0", "1f600", "301", "a0", "d800", "e000", "3042", "200b")) + "_")
        elif k == "e":
            self.put(rng.choice(("", "616263", "e38182", "22275c0a", "ff", "f09f9880", "616")) + "_")
        elif k in "RQ":
            self.constant(d + 1)
        elif k in "AT":
            for _ in range(rng.randrange(3)):
                self.constant(d + 1)
            self.put("E")
        elif k == "V":
            self.path(d + 1)
            k = rng.choice("UTS")
            self.put(k)
            for _ in range(rng.randrange(3) if k != "U" else 0):
                if k == "S":
                    self.ident()
                self.constant(d + 1)
            if k != "U":
                self.put("E")


OLD = ["core", "fmt", "$LT$", "$GT$", "$u20$", "$RF$", "..", ".", "$u7b$", "_$LT$impl", "$C$", "$XX$", "$u0a$", "as", "h01ab", "$BP$", "$u3042$", "$", "$$", "_$$"]


def _symbol():
    if rng.random() < .3:
        parts = ["".join(rng.choice(OLD) for _ in range(rng.randrange(1, 6))) for _ in range(rng.randrange(1, 5))]
        parts += rng.choice(([], ["h0123456789abcdef"], ["h01234567"]))
        s = rng.choice(("_ZN", "_ZN", "ZN", "__ZN")) + "".join(f"{len(p)}{p}" for p in parts) + "E"
    else:
        made = _Symbol()
        made.path()
        if rng.random() < .1:
            made.path()
        s = rng.choice(("_R", "_R", "_R", "R", "__R")) + made.s
    s += rng.choice(("", "", "", "", ".llvm.1234ABCD", ".llvm.xyz", ".cold", "@plt", ".constprop.0.llvm.12"))
    return s if rng.random() < .8 else mutated(s, "_ERCNuBKsv019$", 1)


def demangle():
    for _ in range(12000):
        yield {"op": "demangle", "a": _symbol()}
    for s in ("", "_R", "R", "_ZN", "_ZNE", "ZN3fooE", "_RNvC0", "_RYFG_FGyG_uEuEuC1a1b", "_RMC0" + "R" * 498 + "u", "_RMC0" + "R" * 499 + "u", "_RIC0" + "TT" * 200 + "E" * 401):
        yield {"op": "demangle", "a": s}


def demangle_all():
    for _ in range(2000):
        yield {"op": "demangle.all", "a": "".join(rng.choice((_symbol(), "at ", " ", "\n", "_start", "あ", "(", ")", "_", "0x12: ")) for _ in range(rng.randrange(9)))}


LABELS = ["com", "co", "uk", "jp", "io", "a", "b", "www", "公司", "bücher", "x-y"]


def _rules():
    out = []
    for name in rng.choice((["ICANN"], ["ICANN", "PRIVATE"], ["ICANN", "PRIVATE"], [])):
        out.append(f"// ===BEGIN {name} DOMAINS===")
        for _ in range(rng.randrange(9)):
            rule = ".".join(rng.choice(LABELS) for _ in range(rng.randrange(1, 4)))
            k = rng.random()
            rule = f"*.{rule}" if k < .15 else f"!{rule}" if k < .25 and "." in rule else rule
            out.append(rng.choice((rule, rule, rule, rule + " // note", "  " + rule, "", "// " + rule)))
        out.append(f"// ===END {name} DOMAINS===")
    if rng.random() < .05:
        out.append(rng.choice(("a..b", "!com", ".", "com")))
    return "\n".join(out)


def suffix():
    for _ in range(8000):
        name = ".".join(rng.choice(LABELS + ["xn--55qx5d", "xn--bcher-kva"]) for _ in range(rng.randrange(1, 6)))
        name = rng.choice((name, name, name, name, name + ".", mutated(name, "..ab", 1)))
        yield {"op": "suffix", "a": name, "b": _rules(), "n": rng.choice((0, 0, 1))}


WORDS = ["a", "b", "query", "type", "on2", "id", "_x", "Name", "null1", "fragment", "input"]
STRINGS = ['""', '"a b"', '"\\n"', '"a\\nb"', '"\\u3042\\"\\\\"', '"あ\\t"', '"a\\n  b\\nc"', '"\\n a"', '"\\b"', '"""x"""', '"""\n  a\n    b\n\n  c\n"""', '""" \\""" """',
           '"""a\n\tb"""', '"""a\r\n b\\n"""']
PLACES = ["QUERY", "FIELD", "OBJECT", "ENUM_VALUE", "FIELD_DEFINITION"]


class _Graphql:
    """語の並びを文法どおりに作る。実物に誤りのある書き方(指数の先頭が 0 か 9、1.0 など)は避ける。"""

    def __init__(self):
        self.out = []

    def put(self, *words):
        self.out += words

    def name(self):
        self.put(rng.choice(WORDS))

    def some(self, most, item, *around):
        n = rng.randrange(most + 1)
        if n:
            self.put(*around[:1])
            for _ in range(n):
                item()
            self.put(*around[1:])

    def value(self, constant=False, d=0):
        k = rng.randrange(9 if d < 3 else 7)
        if k == 0 and not constant:
            self.put("$")
            self.name()
        elif k <= 1:
            self.put(rng.choice(("0", "-7", "123456789012", "1.5", "-0.25", "3.125")))
        elif k <= 3:
            self.put(rng.choice(STRINGS))
        elif k <= 5:
            self.put(rng.choice(("true", "false", "null", "RED")))
        elif k == 6:
            self.put("RED")
        elif k == 7:
            self.put("[")
            self.some(3, lambda: self.value(constant, d + 1))
            self.put("]")
        else:
            self.put("{")
            for name in sorted(rng.sample(WORDS, rng.randrange(3))):
                self.put(name, ":")
                self.value(constant, d + 1)
            self.put("}")

    def argument(self, constant=False):
        self.name()
        self.put(":")
        self.value(constant)

    def directives(self, constant=False):
        while rng.random() < .2:
            self.put("@")
            self.name()
            self.some(2, lambda: self.argument(constant), "(", ")")

    def kind(self, d=0):
        if d < 3 and rng.random() < .3:
            self.put("[")
            self.kind(d + 1)
            self.put("]")
        else:
            self.name()
        if rng.random() < .3:
            self.put("!")

    def default(self):
        if rng.random() < .3:
            self.put("=")
            self.value(True)

    def variable(self):
        self.put("$")
        self.name()
        self.put(":")
        self.kind()
        self.default()

    def selections(self, d=0):
        self.put("{")
        for _ in range(rng.randrange(1, 4)):
            k = rng.random()
            if k < .15:
                self.put("...")
                self.name()
                self.directives()
            elif k < .3 and d < 4:
                self.put("...")
                if rng.random() < .7:
                    self.put("on")
                    self.name()
                self.directives()
                self.selections(d + 1)
            else:
                self.name()
                if rng.random() < .2:
                    self.put(":")
                    self.name()
                self.some(2, self.argument, "(", ")")
                self.directives()
                if d < 4 and rng.random() < .3:
                    self.selections(d + 1)
        self.put("}")

    def operation(self):
        k = rng.choice(("", "query", "mutation", "subscription", "fragment"))
        if k:
            self.put(k)
            if k == "fragment":
                self.name()
                self.put("on")
                self.name()
            else:
                if rng.random() < .7:
                    self.name()
                # 実物は subscription の変数の間に区切りを書かない。
                self.some(1 if k == "subscription" else 3, self.variable, "(", ")")
            self.directives()
        self.selections()

    def describe(self):
        if rng.random() < .3:
            self.put(rng.choice(STRINGS))

    def input(self):
        self.describe()
        self.variable_like()
        self.directives(True)

    def variable_like(self):
        self.name()
        self.put(":")
        self.kind()
        self.default()

    def member(self):
        self.describe()
        self.name()
        self.some(2, self.input, "(", ")")
        self.put(":")
        self.kind()
        self.directives(True)

    def constant(self):
        self.describe()
        self.name()
        self.directives(True)

    def names(self, separator):
        if rng.random() < .3:
            self.put(separator)
        self.name()
        while rng.random() < .4:
            self.put(separator)
            self.name()

    def definition(self):
        k = rng.choice(("schema", "directive", "scalar", "type", "type", "interface", "union", "enum", "input"))
        if k == "schema":
            self.put(k)
            self.directives(True)
            self.put("{")
            for name in [n for n in ("query", "mutation", "subscription") if n == "query" or rng.random() < .5]:
                self.put(name, ":")
                self.name()
            return self.put("}")
        if k == "directive":
            self.describe()
            self.put(k, "@")
            self.name()
            self.some(2, self.input, "(", ")")
            self.put(*rng.choice(((), ("repeatable",))), "on", rng.choice(PLACES))
            while rng.random() < .4:
                self.put("|", rng.choice(PLACES))
            return
        self.put("extend") if rng.random() < .3 else self.describe()
        self.put(k)
        self.name()
        if k in ("type", "interface") and rng.random() < .3:
            self.put("implements")
            self.names("&")
            if k == "interface":
                # 実物は、実装するものを足すだけの extend interface を断る。
                self.put("@", "a")
        self.directives(True)
        if k == "union" and rng.random() < .8:
            self.put("=")
            self.names("|")
        elif k in ("type", "interface", "enum", "input"):
            self.some(3, self.constant if k == "enum" else self.input if k == "input" else self.member, "{", "}")

    def text(self):
        if rng.random() < .3:
            at = rng.randrange(len(self.out))
            self.out[at:at + rng.randrange(2)] = [rng.choice(("(", ")", "{", "}", ":", "on", "!", "...", "=", "1", '"', ".", "@", "?"))]
        gap = [" ", " ", " ", "  ", "\n", ",", "\t", " # a\n", "\r\n"]
        # 名前が on の fragment は規格にない。実物は受け入れる。
        if any(self.out[i:i + 2] == ["fragment", "on"] for i in range(len(self.out))):
            return ""
        return rng.choice(("", "", "\ufeff")) + "".join(w + rng.choice(gap) for w in self.out)


def graphql():
    for _ in range(4000):
        for n in (0, 1):
            made = _Graphql()
            for _ in range(rng.randrange(1, 3)):
                made.definition() if n else made.operation()
            yield {"op": "graphql", "a": made.text(), "n": n}


def graphql_minify():
    words = ["a", "b1", "1", "-2.5", "1e5", "1.5E-2", '"a"', '"""b"""', "{", "}", "(", ":", "$", "...", "@", "|"]
    for _ in range(4000):
        yield {"op": "graphql.minify", "a": "".join(rng.choice(words) + rng.choice((" ", ",", "\n", " ", "#c\n", " ")) for _ in range(rng.randrange(9)))}


CSS = ["a", "b", "color", "--x", "-", "--", "-a", "_", "あ", "url(", "URL(", "f(", "(", ")", "[", "]", "{", "}", ":", ";", ",", " ", " ", "\n", "\r\n", "\t", "\f", "/*", "*/", "/**/", "/",
       "*", '"', "'", '"s"', "'t'", "\\", "\\61 ", "\\", "\\0", "\\d800", "\\110000 ", "\\\n", "\0", "\x01", "\x7f", "#", "#a", "#1", "@", "@media", "!", "!important", "0", "1",
       "12", ".5", "+", "+1", "-2.5", "1e3", "1e-", "1E+2", "e", "px", "%", ".", "<!--", "-->", "<", ">", "~=", "|=", "^=", "$=", "*=", "|", "=", "&", "😀", "n", "\u3000"]


def css_tokens():
    for i in range(8000):
        css = "".join(rng.choice(CSS) for _ in range(rng.randrange(1, 4 + i % 9)))
        # 実物は、- の後の \\ が改行を継ぐだけのときも名前の始まりと見なす。
        yield {"op": "css.tokens", "a": css.replace("-\\\n", "-")}


def _values(d=0):
    out = []
    for _ in range(rng.randrange(1, 5)):
        k = rng.random()
        if k < .12 and d < 3:
            open_, close = rng.choice((("(", ")"), ("f(", ")"), ("[", "]"), ("{", "}")))
            out.append(open_ + _values(d + 1) + close)
        else:
            out.append(rng.choice(("red", "1px", "50%", "a", "b", "--x", ":", ",", ".5", "#fff", '"s;"', "url(a;b)", "!important", "! important", "!", ":hover", "+", ">", "/*;*/")))
        out.append(rng.choice((" ", " ", "")))
    return "".join(out)


def _rules_css(d=0):
    out = []
    for _ in range(rng.randrange(1, 4)):
        k = rng.random()
        if k < .4:
            out.append(rng.choice(("color", "a", "--x", "B")) + rng.choice((":", ": ", " :", "")) + _values() + rng.choice((";", ";", "; ", "")))
        elif k < .55:
            out.append(rng.choice(("@media ", "@font-face", "@import ")) + _values() + rng.choice((";", ";", "")))
        else:
            head = rng.choice(("", "", "@media ", "a:hover ", "--x:")) + _values()
            out.append(head + "{" + (_rules_css(d + 1) if d < 3 else "") + rng.choice(("}", "}", "}", "}\n", "")))
    return "".join(out)


def css_rules():
    for _ in range(6000):
        css = _rules_css() if rng.random() < .8 else mutated(_rules_css(), "{}();:! ", 2)
        yield {"op": rng.choice(("css.sheet", "css.items")), "a": rng.choice(("", "", "<!--")) + css}


def css_nth():
    for s in ("even", "ODD", " odd ", "n", "-n", "+n", "+ n", "+-n", "2n+1", "2n-1", "2n - 1", "2n -1", "2n- 1", "2n -", "3", "+3", "-3", "1.5", "2n+ +1", "n-1", "n-1a", "99999999999n-99999999999", "+n-3", "even 1", "\\6e"):
        yield {"op": "css.nth", "a": s}
    for _ in range(3000):
        yield {"op": "css.nth", "a": "".join(rng.choice(("2", "-", "+", "n", "N", "n-", "-n", " ", "1", "10", "/**/", "odd", "x")) for _ in range(rng.randrange(1, 6)))}


def css_number():
    for _ in range(1500):
        yield {"op": "css.number", "a": rng.choice(("", "+", "-")) + rng.choice(("12", "0", "", "007")) + rng.choice((".5", ".125", ".000001")) + rng.choice(("", "e3", "E-2", "e+10"))}


SEL_NAMES = ["div", "span", "em", "section", "x-y"]
SEL_ATTRIBUTES = [("id", ["a", "b", "A"]), ("class", ["a", "a b", " b\u000c c ", "A", ""]), ("lang", ["en", "en-US", "EN", "e"]), ("title", ["en", "a-b", "", "AB", "a b"])]


def _page():
    nodes = [["-", "html", ""], ["0", "head", ""], ["0", "body", ""]]
    for i in range(3, rng.randrange(6, 26)):
        parent = i - 1 if rng.random() < .4 and i > 3 else rng.randrange(2, i)
        nodes.append([str(parent), rng.choice(SEL_NAMES), rng.choice(("", "", "x", " "))]
                     + [f"{k}={rng.choice(v)}" for k, v in SEL_ATTRIBUTES if rng.random() < .35])
    # 文字は子より前に置くので、番号は文書の順でなくてよい。
    return "\n".join("\t".join(n) for n in nodes), len(nodes)


def _compound(d):
    out = [rng.choice(("", "", "*", "*|*", "*|em", "div", "span", "em", "DIV", "section", "x-y", "body"))]
    for _ in range(rng.choice((0, 0, 1, 1, 2)) + (out[0] == "")):
        k = rng.random()
        if k < .3:
            out.append(rng.choice((".a", ".b", "#a", "#b", ".A", ".c", "#1", ".\\61 ")))
        elif k < .55:
            name = rng.choice(("lang", "title", "LANG", "class", "id", "*|lang", "|title"))
            test = rng.choice(("=", "~=", "|=", "^=", "$=", "*=", " = ", "~ ="[:rng.choice((1, 3))] + "="))
            value = rng.choice(("en", "EN", '"en"', "'a b'", '""', "b", '"US"', "a-b", "1"))
            out.append(rng.choice((f"[{name}]", f"[ {name}{test}{value}]", f"[{name}{test}{value} {rng.choice('iISsx')}]", f"[{name}{test}{value}")) if rng.random() < .93 else "[]")
        elif k < .75 or d > 2:
            of = f" of {_selectors(d + 1)}" if rng.random() < .3 and d < 3 else ""
            nth = rng.choice(("odd", "2n+1", "-n+3", "3", "n", "0n+2", "3n - 1", "-2n-1", "even", "x"))
            out.append(rng.choice((":first-child", ":last-child", ":only-child", ":first-of-type", ":last-of-type", ":only-of-type", ":root", ":empty", ":scope", ":hover", "::before", ":EMPTY",
                                   f":nth-child({nth}{of})", f":nth-last-child( {nth}{of} )", f":nth-of-type({nth})", f":nth-last-of-type({nth})")))
        else:
            relative = rng.choice(("", "", "> ", "+ ", "~", ">"))
            out.append(rng.choice((f":is({_selectors(d + 1)})", f":where( {_selectors(d + 1)} )", f":not({_selectors(d + 1)})", f":has({relative}{_selectors(d + 1)})", ":is()", ":not()", f":IS({_selectors(d + 1)}")))
    return "".join(out)


def _selectors(d=0):
    return rng.choice((",", " , ", ", ")).join(
        rng.choice((" ", " > ", "+", " ~ ", ">")).join(_compound(d) for _ in range(rng.choice((1, 1, 2, 2, 3)))) for _ in range(rng.choice((1, 1, 1, 2, 3))))


KEYS = ["a", "b", "/", "~", "", "0", "-", "a/b", "日"]


def _json(d=0):
    k = rng.random()
    if d < 3 and k < .35:
        return {rng.choice(KEYS): _json(d + 1) for _ in range(rng.randrange(4))}
    if d < 3 and k < .6:
        return [_json(d + 1) for _ in range(rng.randrange(5))]
    return rng.choice((None, True, False, 0, 1, 2, -1, "", "a", "x~y"))


def _edited(value, d=0):
    """少しだけ変えた写し。"""
    if rng.random() < .15:
        return _json(d)
    if isinstance(value, dict):
        out = {k: _edited(v, d + 1) for k, v in value.items() if rng.random() > .15}
        return {**out, rng.choice(KEYS): _json(d + 1)} if rng.random() < .3 else out
    if isinstance(value, list):
        out = [_edited(v, d + 1) for v in value if rng.random() > .1]
        if rng.random() < .3:
            out.insert(rng.randrange(len(out) + 1), _json(d + 1))
        return out
    return value


def _pointer(value):
    out = ""
    while isinstance(value, (dict, list)) and rng.random() < .8:
        if isinstance(value, dict):
            key = rng.choice([*value, rng.choice(KEYS)])
            value = value.get(key)
        else:
            key = rng.choice((*range(len(value)), len(value), "-", "01", "+1", "x")[-9:])
            value = value[key] if isinstance(key, int) and key < len(value) else None
        out += "/" + str(key).replace("~", "~0").replace("/", "~1")
    return mutated(out, "/~01a", 1) if rng.random() < .05 else out


def json_point():
    for _ in range(4000):
        value = _json()
        yield {"op": "json.point", "a": json.dumps(value), "b": _pointer(value)}


def json_patch():
    for _ in range(6000):
        value = _json()
        patch = []
        for _ in range(rng.randrange(1, 4)):
            step = {"op": rng.choice(("add", "add", "remove", "replace", "move", "copy", "test")), "path": _pointer(value)}
            if step["op"] in ("move", "copy"):
                step["from"] = _pointer(value)
            if step["op"] in ("add", "replace", "test"):
                step["value"] = _json(2)
            if rng.random() < .02:
                step.pop(rng.choice(list(step)))
            patch.append(step)
        yield {"op": "json.patch", "a": json.dumps(value), "b": json.dumps(patch)}


def json_merge():
    for i in range(6000):
        value = _json()
        yield {"op": ("json.merge", "json.diff")[i % 2], "a": json.dumps(value), "b": json.dumps(_edited(value))}


def _crossed(selector):
    """閉じ括弧が、開いている括弧と食い違うか。"""
    open_ = []
    for c in selector:
        if c in "([":
            open_.append(")" if c == "(" else "]")
        elif c in ")]" and (not open_ or open_.pop() != c):
            return True
    return False


def select():
    for i in range(8000):
        if i % 10 == 0:
            page, size = _page()
        selector = _selectors() if rng.random() < .9 else mutated(_selectors(), "()[]>+~,.#: *|", 1)
        yield {"op": "select", "a": selector, "b": page, "n": rng.choice((0, 0, 2, rng.randrange(size)))}


# 実物が壊れた名前を途中まで展開したものは、比べようがない。
SAME = {
    # 実物は、文書全体をその場所へ移す(RFC 6902 では何も起きない)操作を拒む。
    "json.patch": lambda case, rust, blood: rust == blood or rust == "error" and any(
        s.get("op") == "move" and s.get("from") == s.get("path") == "" for s in json.loads(case["b"])),
    # :is と :where の捨てる枝に食い違う括弧があると、仕様では全体が無効になるが、実物は見落とすことがある。
    "select": lambda case, rust, blood: blood == "error" and (_crossed(case["a"])
                                                              # |a は「名前空間のない a」。木に名前空間がないので読まない。
                                                              or re.search(r"(^|[^*\w])\|[\w*]", case["a"]) is not None),
    # 実物は値を 32 ビットの小数に丸める。
    "css.number": lambda case, rust, blood: abs(rust - blood) <= 1e-6 * abs(blood),
    "demangle.all": lambda case, rust, blood: rust == "broken",
    # *.a と c.b.a があるとき、実物は b.a に *.a を当てない。
    "suffix": lambda case, rust, blood: rust == blood or "*." in case["b"] and len(blood) > len(rust),
    "graphql": lambda case, rust, blood: rust in ("lossy", blood),
    # 1... は数として読めないので、間を空けるのが正しい。
    "graphql.minify": lambda case, rust, blood: rust == blood.replace(" ...", "..."),
}


HTML = ("a b i em font nobr code p div span ul li dl dt dd h1 h2 table tbody thead tfoot tr td th caption colgroup col form input button select option optgroup "
        "textarea title style script noscript template svg math br hr img pre listing iframe object marquee applet frameset frame noframes body head html "
        "address section ruby rb rt rp rtc plaintext xmp image isindex meta link base wbr param source details main search dialog menu").split()
FOREIGN = "svg math path foreignobject desc title mi mo mtext annotation-xml mglyph malignmark clippath g lineargradient font script style".split()
ATTRIBUTES = ["class", "id", "type", "href", "color", "xlink:href", "xml:lang", "xmlns", "xmlns:xlink", "viewbox", "definitionurl", "encoding", "form", "ID", "a\0b", "=x", '"', "é"]
VALUES = ["", "x", "hidden", "HIDDEN", "text/html", "a b", "&amp;", "&lt", "&copy=1", "&copy;", "?a=1&b=2&not", "<", "é&#233;", "\0", "a\r\nb", "&ampx", "&#x41"]
WORDS = ["x", "a b", " ", "\n", "\n\n", "\r\n", "\0", " y ", "&amp;", "&lt", "&notin;", "&notit;", "&#65;", "&#x80;", "&#0;", "&#xD800;", "&#1114112;", "&#", "&#x", "&", "&;", "&x;", "&NotEqualTilde;",
         "&CounterClockwiseContourIntegral;", "&#10;", "<", "</", "</>", "<!", "<?php x?>", "é", "\ufeff", "]]>", ">", "'", '"', "\t\f", "&#13;", "&#x99999999999;"]
COMMENTS = ["<!---->", "<!-->", "<!--->", "<!--x-->", "<!--x--!>", "<!--x--", "<!--<!--x-->", "<!--a--b-->", "<!-x>", "<!--\0-->", "<!----!>", "<!--x-", "<!--->-->", "</ x>", "<![CDATA[x]]>", "<![CDATA[a]]b]]]>", "<![CDATA[\0 ]]", "<!--x--!-->"]
IDS = ["-//W3C//DTD HTML 4.01//EN", "-//W3C//DTD HTML 4.01 Transitional//EN", "-//W3C//DTD XHTML 1.0 Transitional//EN", "-//w3c//dtd html 3.2//en", "html", "", "-//IETF//DTD HTML 2.0//EN", "x\0"]
SYSTEMS = ["about:legacy-compat", "http://www.w3.org/TR/html4/strict.dtd", "http://www.ibm.com/data/dtd/v11/ibmxhtml1-transitional.dtd", ""]


def _doctype():
    q = rng.choice("\"'")
    parts = [rng.choice(["<!DOCTYPE", "<!doctype", "<!docType "]), rng.choice([" ", "", "\n"]), rng.choice(["html", "HTML", "x", "", "html\0"])]
    if rng.random() < .6:
        parts += [rng.choice([" ", ""]), rng.choice(["PUBLIC", "public", "SYSTEM", "system", "PUBLI"]), rng.choice([" ", "", "  "])]
        parts += [q, rng.choice(IDS + SYSTEMS), rng.choice([q, q, q, ""])]
        if rng.random() < .6:
            parts += [rng.choice([" ", ""]), q, rng.choice(SYSTEMS), rng.choice([q, q, q, ""])]
    return "".join(parts) + rng.choice([">", ">", ">", " >", " x>", ""])


def _tag(names, near):
    name = rng.choice(near if near and rng.random() < .5 else names)
    if rng.random() < .1:
        name = name.upper()
    if rng.random() < .4:
        return f"</{name}" + rng.choice([">", ">", ">", " >", " x=1>", "/>"])
    out = "<" + name
    for _ in range(rng.choice([0, 0, 0, 1, 1, 2, 3])):
        q = rng.choice(["'", '"', ""])
        out += rng.choice([" ", " ", "\n", "/", " / "]) + rng.choice(ATTRIBUTES)
        if rng.random() < .8:
            out += rng.choice(["=", "=", " = "]) + q + rng.choice(VALUES) + q
    return out + rng.choice([">"] * 8 + ["/>", " />", ""])


def _html(names, near):
    out = []
    for _ in range(rng.randrange(1, 16)):
        x = rng.random()
        out.append(_tag(names, near) if x < .7 else rng.choice(WORDS) if x < .92 else rng.choice(COMMENTS))
    return "".join(out)


# 似た仲間どうしが続くように、組を決めて作る。
GROUPS = [
    "table tbody thead tfoot tr td th caption colgroup col template input form script style".split(),
    "a b i em font nobr p div table td object".split(),
    "select option optgroup hr input button selectedcontent".split(),
    "head title meta link noscript script style template body html noframes base".split(),
    "frameset frame noframes html body p".split(),
    "ul li dl dt dd p div address button h1 h2".split(),
    "svg math foreignobject desc title mi mtext annotation-xml p div table font a path clippath mglyph script style template".split(),
    "ruby rb rt rtc rp span".split(),
    "form div template p table input button".split(),
    [],
]


def html():
    for n in range(6000):
        near = rng.choice(GROUPS)
        head = _doctype() if rng.random() < .3 else "<!doctype html>" if rng.random() < .5 else ""
        yield {"op": "html", "a": head + _html(HTML + (FOREIGN if n % 3 == 0 else []), near), "n": rng.choice([0, 0, 1])}
    for _ in range(1000):
        yield {"op": "html", "a": _doctype() + rng.choice(["x", "<table><p>", " <!--x-->"]), "n": 0}


def html_script():
    parts = ["<!--", "-->", "--", "-", "<script", "</script", ">", " ", "/", "x", "<", "<!", "!", "</", "\0", "</scrip>", "<script>", "</script>", "\n", "&amp;", "</script x"]
    for _ in range(3000):
        tag = rng.choice(["script", "script", "script", "style", "title", "textarea", "xmp", "plaintext", "noscript", "iframe"])
        swap = [p.replace("script", tag) for p in parts] if rng.random() < .7 else parts
        yield {"op": "html", "a": f"<{tag}>" + "".join(rng.choice(swap) for _ in range(rng.randrange(1, 12))) + rng.choice(["", f"</{tag}>y", f"</{tag.upper()} >y"]), "n": rng.choice([0, 1])}


def html_fragment():
    contexts = "div td tr table tbody select template html head body colgroup caption frameset title script style textarea noscript plaintext p a button form option".split()
    foreign = ["svg svg", "svg foreignObject", "svg desc", "svg path", "math math", "math mi", "math annotation-xml"]
    for _ in range(6000):
        b = rng.choice(contexts if rng.random() < .8 else foreign)
        yield {"op": "html.fragment", "a": _html(HTML + FOREIGN, rng.choice(GROUPS)), "b": b, "n": rng.choice([0, 0, 1])}


def html_find():
    lists = ["p", "div p", "td, th", "li:first-child", "p:last-child", "[id]", "[type=hidden i]", "b > i", "tr > td + td", ":not(div)", "ul li:nth-child(2n+1)", ":has(> b)", "svg *", "p:empty", ":only-child", "a:nth-last-of-type(1)", "* ~ *"]
    for _ in range(2000):
        # scraper の木は <template> の中身を分けないので、入れない。
        yield {"op": "html.find", "a": _html([n for n in HTML if n != "template"], [n for n in rng.choice(GROUPS) if n != "template"]) + "x</p>", "b": rng.choice(lists), "n": 0}


def cesu8():
    for _ in range(2000):
        yield {"op": "cesu8", "a": string(["a", "\0", "é", "日", "😀", "\U00010000", "\U0010ffff", "\uffff", "\ud7ff"], 8), "n": rng.choice([0, 1])}


def cesu8_decode():
    parts = [b"a", b"\0", b"\xc0\x80", "é日".encode(), "😀".encode(), b"\xed\xa0\x81", b"\xed\xb0\x81", b"\xed\xaf\xbf\xed\xbf\xbf", b"\xed\xa0\x80\xed\xb0\x80", b"\xed\x9f\xbf", b"\xed", b"\xa0", b"\xe0\x80\x80", b"\xc1\x81"]
    for _ in range(6000):
        data = b"".join(rng.choice(parts[:10] if rng.random() < .9 else parts) for _ in range(rng.randrange(6)))
        yield {"op": "cesu8.decode", "xs": [*data], "n": rng.choice([0, 1])}


def resolv():
    ips = ["1.1.1.1", "10.0.0.0", "10.1.0.0", "10.1.2.0", "0.0.0.0", "1.2.3", "01.2.3.4", "::1", "fe80::1%eth0", "fe80::1%", "1.1.1.1%eth0", "::ffff:1.2.3.4", "2001:db8::", "::", "x", "10.0.0.0/255.0.0.0", "10.0.0.0/::", "2001:db8::/ffff::", "1.1.1.1/", "0.0.0.0/1.1.1.1"]
    names = ["example.com", "a.b,c", "local", "日本", ","]
    options = ["debug", "ndots:3", "ndots:x", "ndots", "timeout:1", "timeout:99999999999", "attempts:4", "rotate", "rotate:1", "no-check-names", "inet6", "ip6-bytestring", "ip6-dotint", "no-ip6-dotint", "edns0", "single-request",
               "single-request-reopen", "no-reload", "trust-ad", "no-tld-query", "use-vc", "no-aaaa", "what", ":", "ndots:1:2", "ndots:"]
    words = {"nameserver": ips, "domain": names, "search": names, "sortlist": ips, "options": options, "lookup": ["file", "bind", "yp"], "family": ["inet4", "inet6", "x"], "nope": names, "": names}
    for _ in range(4000):
        lines = []
        for _ in range(rng.randrange(9)):
            key = rng.choice(list(words))
            line = rng.choice(["", "", " ", "\t"]) + key + "".join(rng.choice([" ", "\t", "  "]) + rng.choice(words[key]) for _ in range(rng.choice([0, 1, 1, 1, 2, 3, 8])))
            line = (line + rng.choice(["", "", "", " # x", ";x", "#", "\r"])).encode()
            lines.append(line + rng.choice([b""] * 9 + [b"\xff", b"#\xff"]) if rng.random() < .95 else b" ;\xff")
        yield {"op": "resolv", "xs": [*b"\n".join(lines)]}


def _number(form, x, width):
    if form == 0:
        return x.to_bytes(width, "little")
    if form == 1:
        size = 0 if x < 251 else 2 if x < 1 << 16 else 4 if x < 1 << 32 else 8
        # ときどき、要るより長い形にする。
        size = 2 << rng.randrange(3) if rng.random() < .02 and x < 1 << 16 else size
        return bytes([x]) if not size else bytes([{2: 251, 4: 252, 8: 253}[size]]) + x.to_bytes(size, "little")
    out = []
    while x >= 128:
        out.append(x & 127 | 128)
        x >>= 7
    return bytes([x | 128, 0] if rng.random() < .02 else [x]) if not out else bytes(out + [x])


def _signed(form, x, width):
    return _number(form, x % (1 << 8 * width) if form == 0 else (x << 1 if x >= 0 else ~x << 1 | 1), width)


def _some(width):
    return rng.choice([rng.randrange(1 << 8 * width), rng.randrange(260), 250, 251, 127, 128, (1 << rng.randrange(1, 8 * width + 1)) - 1])


def bincode():
    for i in range(9000):
        form = i % 3
        # 数の幅は、ときどきわざと超える。
        width = lambda w: 8 if form and rng.random() < .01 else w
        near = lambda w: rng.choice([1, -1]) * (_some(w) >> 1)
        words, data = string("ab é名\0", rng.choice([3, 80])).encode(), rng.randbytes(rng.choice([0, 3, 300]))
        parts = [rng.randbytes(1), *(_number(form, _some(width(w)), 8 if form else w) for w in (2, 4, 8)), bytes([rng.randrange(2)])]
        parts += [rng.randbytes(1), *(_signed(form, near(w), w) for w in (2, 4, 8)), rng.randbytes(12)]
        parts += [rng.choice([b"\0", b"\1" + _number(form, _some(4), 4)]), rng.choice([_number(form, 0, 4), _number(form, 1, 4) + _signed(form, near(2), 2), _number(form, 1, 4) + _signed(form, near(2), 2)])]
        parts += [_number(form, len(words), 8), words, _number(form, len(data), 8), data]
        items = [_number(form, _some(2), 2) for _ in range(rng.randrange(4))]
        whole = [*b"".join(parts + [_number(form, len(items), 8), *items])]
        yield {"op": "bincode", "n": form, "p": whole}
        for _ in range(rng.randrange(1, 3)):
            whole[rng.randrange(len(whole))] = rng.choice([0, 1, 2, 127, 128, 251, 254, 255, rng.randrange(256)])
        yield {"op": "bincode", "n": form, "p": whole[:rng.randrange(len(whole))] if rng.random() < .2 else whole + [0] * (rng.random() < .1)}
        yield {"op": "bincode.write", "n": form, "a": string("ab é名\0", 9), "xs": [_some(8), _some(8)], "fs": [rng.choice([0.0, 0.1, -1e30, 1.5])], "p": [*rng.randbytes(rng.choice([0, 3, 300]))]}

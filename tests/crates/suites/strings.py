"""文字列の加工・表示・雛形"""
import json
import re
import unicodedata
from pathlib import Path

from cases import mutated, octets, rng, string


def natord():
    for _ in range(4000):
        a = string("ab A9012 .あÉé", 12)
        yield {"op": "natord", "a": a, "b": rng.choice((mutated(a, "aAB 0193.é"), string("ab A9012", 12)))}


def version():
    def one():
        parts = [rng.choice(("0", "1", "2", "10", "02", "3a", "rc1", "RC2", "beta", "v1", "20240101999", "é", "b")) for _ in range(rng.randrange(6))]
        return "".join(p + rng.choice("...-_ +") for p in parts)[: None if rng.random() < .3 else -1]
    for _ in range(6000):
        a = one()
        yield {"op": "version", "a": a, "b": rng.choice((one(), mutated(a, "0123.-ab"))), "n": rng.choice((0, 0, 1, 4, 5, 8))}


def wildmatch():
    for _ in range(6000):
        n, text = rng.randrange(4), string("abAé*?日", 12)
        many, one = "%_" if n > 1 else "*?"
        cut = [rng.choice((c, c, c, c.swapcase(), one, many, many + many, "")) for c in text]
        yield {"op": "wildmatch", "a": rng.choice(("".join(cut), string("aAbÉ日" + many * 3 + one, 7))), "b": text, "n": n}


def unescaper():
    parts = ["a", "é", "\\n", "\\t", "\\b\\f\\r\\v", "\\\\", "\\'", '\\"', "\\/", "\\q", "\\8", "\\", "\\x41", "\\xfF", "\\x4", "\\xg1", "\\u3042", "\\ud800", "\\u30", "\\u{1f600}", "\\u{0000000041}",
             "\\u{110000}", "\\u{12", "\\u{}", "\\u{g}", "\\0", "\\101", "\\377", "\\400", "\\78", "7", "}"]
    for _ in range(6000):
        yield {"op": "unescaper", "a": "".join(rng.choice(parts) for _ in range(rng.randrange(1, 6)))}


def shellexpand():
    parts = ["~", "/", "a", " ", "$A", "$E", "$T", "$NO", "$日", "$日本", "${A}", "${NO}", "${NO:-b c}", "${A:-b}", "${E:-b}", "${:-b}", "${}", "${A", "$$", "$", "}", "{", ":-", "_1", "-"]
    for _ in range(6000):
        yield {"op": "shellexpand", "a": rng.choice(("", "", "~", "~/")) + "".join(rng.choice(parts) for _ in range(rng.randrange(6))), "n": rng.choice((0, 1, 1))}


def slug():
    for _ in range(3000):
        yield {"op": "slug", "a": string("aZ09 -_!.éßŁж日本한ひカ☃🅶\ue000\u0301ǅ٣𝐚", 14), "b": rng.choice(("[?]", "", "?"))}
    for start in range(0, 0x24000, 512):
        yield {"op": "deunicode", "xs": [x for x in range(start, start + 512) if not 0xd800 <= x < 0xe000]}


_WORDS = """box church class dish buzz query key soliloquy leaf loaf wolf scarf hoof knife wife life bus alias atlas menu cactus octopus virus alumnus analysis crisis testis matrix vertex index
    house blouse child criterion phenomenon datum medium bacterium alumna seraph cherub hero potato photo piano japanese cheese gas iris campus status series movie quiz ox man woman foot goose tooth
    mouse louse slice eave die yes database hive archive native shoe toe olive wave valve curve news rice sheep software crate day boy guy tax axis bureau plateau diagram canvas basis thesis synopsis
    parenthesis prognosis diagnosis tree user account category address lens tie cookie proof chief""".split()
_REGULAR = "item order user account category address box church crate tree query key class".split()


def inflector():
    for w in _WORDS + ["".join(rng.choice(("a", "e", "i", "o", "u", "s", "x", "y", "ch", "f", "l", "v", "es", "us", "is", "t", "n", "r")) for _ in range(rng.randrange(2, 7))) for _ in range(3000)]:
        for form in (w, w + "s", w + "es", w[:-1] + "ies", w[:-1] + "ves", "foo_" + w):
            yield {"op": "inflector.plural", "a": form}
            yield {"op": "inflector.singular", "a": form}
    for _ in range(3000):
        words = [rng.choice(_REGULAR) for _ in range(rng.randrange(1, 5))]
        name = rng.choice((*(sep.join(words) for sep in "_- "), "".join(w.title() for w in words), words[0] + "".join(w.title() for w in words[1:]), "shop::" + "".join(w.title() for w in words)))
        yield {"op": "inflector", "a": name, "n": rng.choice((rng.randrange(130), rng.randrange(1 << 53)))}


def num_format():
    source = (Path(__file__).resolve().parents[3] / "pkgs/num_format/num_format_data.blood").read_text()
    names = [n for row in re.findall(r', \d, " (.*) "', source) for n in row.split()]
    for name in names * 6 + ["", " ", "en ", "xx", "EN", "de fr"]:
        yield {"op": "num_format", "a": name, "xs": [rng.choice((rng.getrandbits(rng.randrange(1, 65)), 0, 999, 1000, (1 << 64) - 1234567, 1 << 63))]}


def pretty_hex():
    for _ in range(4000):
        data = [b for _ in range(rng.randrange(7)) for b in rng.choice(([0] * rng.randrange(40), octets(20), [*b"text ~\x7f"]))]
        yield {"op": "pretty_hex", "p": data, "n": rng.randrange(16), "xs": [rng.choice((0, 1, 4, 7, 16, 16, 40)), rng.randrange(5), rng.randrange(5), rng.randrange(1, 60), rng.choice((0, 0, 100, 0xffc0, 0xffffe0, 0xfffffff0))]}


def tree():
    for _ in range(3000):
        depths = [0]
        for _ in range(rng.randrange(12)): depths.append(rng.randrange(1, depths[-1] + 2))
        yield {"op": "tree", "xs": depths, "ss": [rng.choice(("a", "src", "b\nc", "日本\r\nx\n", "p\n\nq", "")) for _ in depths]}


def roff():
    for _ in range(5000):
        kinds = [rng.choice((0, 0, 0, 1, 2, 3, 4, 5)) for _ in range(rng.randrange(8))]
        yield {"op": "roff", "xs": kinds, "ss": ["x" if k == 3 else string("ab .'-\\\n" if k < 5 else "ab .'-\\\"", 7) for k in kinds]}


def linkify():
    common = ["http://", "https:", "://", "//", "ftp", "x-y+z", "3", "mailto:", "example.org", "a.b-c.dé", "localhost", "1.2.3.4", "1.2", "[::1]", "[fe80::1%eth0]", "[g]", "user", "user:pw@", "@", ":80",
              "/", "/a_(b)", "?q=1&r", "/#x", ".", "..", ",", "-", "_", "~", "!", "*", "'", '"', "(", ")", "[", "]", "{", "}", "|", "<", ">", " ", " ", "\n", "é", "日", "\u00a0", "%20", ";", "="]
    for k in range(12000):
        parts = common + ["#", "x.みんな", "\u3000", "\u0085", "HTTP"] * (k % 3 == 0)
        noise = lambda most: "".join(rng.choice(parts) for _ in range(rng.randrange(most)))
        host = ".".join(rng.choice(("a", "ex-1", "é", "org", "7", rng.choice(("-b", "日本", "x_y")))) for _ in range(rng.randrange(1, 4))) + rng.choice((".com", ".com", ""))
        link = rng.choice(("http://", "https://", "ftp://", "x+y://", "3http://", "", "u.v@", "a..b@", "'http://", '"')) + rng.choice(("", "", "", "", "u:p@")) + host + rng.choice(("", ":80", "/", "/", "?q"))
        yield {"op": "linkify", "a": rng.choice((noise(14), noise(4) + link + noise(6), link + noise(3) + " " + link)), "n": rng.choice((0, 0, 4, 12, 28, rng.randrange(32)))}


_LETTERS = "aAkKsSſßẞiIıİÅΣσςΐŐőǰŉﬁﬀᾳᾼΆ㎒Ａｱ①\u0301\u030a\u0345\u0307éÉ\u1e9eԱև日"


def caseless():
    for start in range(0, 0x1ea00, 64):
        # std の畳み込みは、本物より新しい Unicode の文字も知っている。
        a = "".join(chr(x) for x in range(start, start + 64) if unicodedata.category(chr(x)) not in ("Cs", "Cn"))
        yield {"op": "caseless", "a": a, "b": a.upper()}
    for _ in range(4000):
        a = string(_LETTERS, 5)
        yield {"op": "caseless", "a": a, "b": rng.choice((mutated(a, _LETTERS), a.casefold(), a.upper(), unicodedata.normalize(rng.choice(("NFC", "NFD", "NFKC", "NFKD")), a).swapcase()))}


def security():
    planes = [*range(0, 0x18000, 128), *range(0x1b000, 0x20000, 128), 0x2f800, 0x30000, 0x31300, 0xe0000, 0xe0100, 0x10ff80]
    for start in planes:
        xs = [x for x in range(start, start + 128) if not 0xd800 <= x < 0xe000]
        yield {"op": "security.chars", "xs": xs}
        yield {"op": "security", "a": "".join(map(chr, xs))}
    pools = ["paylrou1l0I", "раурсо", "ραυοι", "東京漢字", "タワひら", "한국", "ㄅㄆ", "हिन्दी", "กขค", "éüńł", "_-.·'", "\u200d\u0301\u3099ー々", "ᚠᚢ", "\u0378\U0001f600", "१२٣۴"]
    for _ in range(6000):
        picked = [rng.choice(rng.sample(pools, 2)) for _ in range(rng.randrange(1, 9))]
        a = "".join(rng.choice(p) for p in rng.choice((picked, picked[:1] * 4, (picked * 2)[:2] * 3)))
        yield {"op": "security", "a": a, "b": rng.choice((a, mutated(a, "aо0Ol1")))}


_STEMS = {
    0: ("bcdefgiklmnorstvæøå", "sikker venlig kærlig bygning gudd undersøg", "hederne erendes elig løst gt dt igst s e els"),
    1: ("abcdeilnoprstuwy'", "gener commun arsen hop run fall controll sky succeed relat condition sens hopeful vietnam", "ing ed edly eed s ies ied sses ational tional izer li ogi ousli fulness biliti lessli ative icate ness ement ion al e l y 's able"),
    2: ("abcdeilnoprstuqyéèçïë", "contin maj abil par col tap cha jou quarant agg", "ement ements usement ivement ativement ablement ièrement ité ivité abilité icité ateur icateur logie ution ence euse eux aux eaux amment emment ments ment issement issante iraIent ions ées erait asse ât ion ier ière e ë s guë onn ett ell"),
    3: ("abcdeghiklmnorstuyßäöü", "auf kenntnis haus bau freund ewig", "en ern em es e er est st ung igung end ig lich keit lichkeit igkeit heit isch ik nisse s niss eig"),
    4: ("abcdeghiilnoprstuvzàòú", "abil quot gioc par", "azione icazione logia uzione enza amento amente ivamente abilmente osamente ità abilità ivo ativo icativa gliela arlo endola ando erebbe iscono ato chi ghe io e isti"),
    5: ("abdegiklnorstvæøå", "hav venn arbeid", "heter hetene ert erte ks s dt vt elig hetslov slov ene et ast es"),
    6: ("abcdeghilmnoprstuvãõçáéíóúê", "quil par abil", "ação ações logia ução uções ência amente ivamente icamente avelmente idade abilidade ivo ativa eira iras ara arão íamos ássemos a os i ci gue cie ç é ê"),
    7: ("абвгдеиклмноптуыьюя", "важн книг", "вшись ивши ывшись ее ому ейшее нный ующий авшая ся сь ла нно уйте ешь ила иями остью ость ости и ь нн ейш"),
    8: ("abcdegilmnoprstuvyáéíñü", "lleg habl abil", "ándomelo iéndola yendo uyendo ársela arlo ico amente ivamente ativamente ablemente idad abilidad ivo ativa logía ución encias ación icación uya uyeron aría guen emos gué gue en os ó ía"),
    9: ("abdefgiklnorstväöå", "vän arbet", "heterna arna ornas ens s kt tt dd lig löst fullt els ig ast andet"),
}


def stemmer():
    for n, (letters, roots, endings) in _STEMS.items():
        roots, endings = roots.split(), endings.split()
        for _ in range(600):
            words = [rng.choice((rng.choice(roots), string(letters, 5), string(letters, 9))) + "".join(rng.choice(endings) for _ in range(rng.choice((0, 1, 1, 2, 3)))) for _ in range(10)]
            yield {"op": "stemmer", "n": n, "ss": words}


_DATA = {"s": "a<b>&'\"", "e": "", "n": 0, "m": 12, "t": True, "f": False, "z": None, "xs": [1, "two", None], "no": [], "rows": [{"k": "x", "sub": [1, 2]}, {"k": "y&", "sub": []}],
         "o": {"p": {"q": "deep"}, "s": "inner", "0": "zero"}, "日": "sun"}


def tinytemplate():
    texts, others = ["s", "e", "n", "m", "t", "z", "o.p.q", "o.s", "xs.1", "rows.0.k", "o.0", "日"], ["xs", "no", "rows", "o", "@root", "xs.9", "nope", "@index", "x", "y", "@", ""]
    dash = lambda: rng.choice(("", "", "-"))

    def block(depth, names):
        """names は、囲みの中で使える名前と、その値の道。"""
        text = lambda: rng.choice(others if rng.random() < .04 else texts + [n for n in names if n[0] == "@" or n in ("xk", "yk")] * 3).replace("xk", "x.k").replace("yk", "y.k")
        out = []
        for _ in range(rng.randrange(1, 4)):
            kind = rng.randrange(12 if depth else 7)
            open_, close = f"{{{{{dash()} ", f" {dash()}}}}}"
            name = rng.choice("xy")
            if kind < 3: out.append(rng.choice((" ", "a", "\n b ", "\\{x}", "}", " \t", "<")))
            elif kind < 5: out.append(f"{{{dash()}{text()}{dash()}}}")
            elif kind == 5: out.append(f"{{{text()} | {rng.choice(('unescaped', 'unescaped', 'up'))}}}")
            elif kind == 6: out.append(rng.choice(("{# note #}", "{#- note -#}", f"{open_}call row with {rng.choice(('rows.0', 'rows.1', 'o'))}{close}")))
            elif kind == 7: out.append(f"{open_}if {rng.choice(('', 'not '))}{rng.choice((text(), 'xs', 'no', 'o'))}{close}{block(depth - 1, names)}{open_}endif{close}")
            elif kind == 8: out.append(f"{open_}if {text()}{close}{block(depth - 1, names)}{open_}else{close}{block(depth - 1, names)}{open_}endif{close}")
            elif kind == 9: out.append(f"{open_}with {rng.choice(('rows.0', 'rows.1'))} as {name}{close}{block(depth - 1, names + [name + 'k'])}{open_}endwith{close}")
            else: out.append(f"{open_}for {name} in rows{close}{block(depth - 1, names + [name + 'k', '@index', '@first', '@last'])}{open_}endfor{close}")
        return "".join(out)
    for _ in range(8000):
        a = block(3, [])
        if rng.random() < .15: a = mutated(a, "{}#-\n x")
        # 本物は、末尾の \ と、{#} と、道の無い not で落ちる。
        if re.search(r"\\$|\{#\}|if\s+not\s*-?\s*\}", a): continue
        yield {"op": "tinytemplate", "a": a, "b": rng.choice(("<{k}>", "<{k}>", "{@root}")), "n": rng.choice((0, 1, 1, 1)), "ss": [json.dumps(_DATA, ensure_ascii=False)]}


_HANDS = {"e": "", "f": False, "m": 12, "n": 0, "no": [], "o": {"p": {"q": "deep"}, "s": "in&", "x y": "sp"}, "rows": [{"k": "x", "sub": [1, 2]}, {"k": "y=", "sub": []}], "s": "a<b>\"'`", "t": True, "z": None}


def _hands(depth, names, loops, partials):
    """names は、いまの値と as で付けた名前から届く道。loops は、囲む each の数。"""
    path = lambda: rng.choice(names + ["@root.s", "@root.o.p.q", "nope", "nope.x"] + ["@index", "@first", "@last"] * bool(loops) + ["@../index"] * (loops > 1))
    top = names[0] != "k"
    dash = lambda: "~" if rng.random() < .1 else ""
    tag = lambda mark, body: f"{{{{{dash()}{mark}{body}{dash()}}}}}"
    line = lambda: rng.choice(("", "", "", "\n", "\n  ", " "))
    inner = lambda names=names, loops=loops: line() + _hands(depth - 1, names, loops, partials) + line()
    value = lambda: rng.choice((path(), path(), '"lit"', "'x'", "3", "-1.5", "true", "null", f"(eq {path()} {path()})", f"(not {path()})", f"(up {path()})", "(len rows)" if top else "(len k)"))
    out = []
    for _ in range(rng.randrange(1, 4)):
        kind = rng.randrange(18 if depth else 9)
        if kind < 3: out.append(rng.choice((" ", "a", "\n", " b\n", "\n  c", "}", "<", "\\{{s}}", "\\\\{{m}}", "日 ")))
        elif kind < 5: out.append(tag("", path()))
        elif kind == 5: out.append(rng.choice(("{{{%s}}}", "{{&%s}}", "{{~{%s}~}}")) % path())
        elif kind == 6: out.append(tag("", rng.choice((f"up {value()}", f"lookup @root.o {rng.choice(('@root.nope', chr(34) + 's' + chr(34)))}", f"{rng.choice(('eq', 'ne', 'gt', 'gte', 'lt', 'lte', 'and', 'or'))} {value()} {value()}"))))
        elif kind == 7: out.append(rng.choice(("{{! note }}", "{{!-- a }} b --}}", "\n  {{! alone }}\n")))
        elif kind == 8:
            out.append("." + rng.choice((tag("> ", partials[0]), tag("> ", f"{partials[0]} h={path()}"), tag("> ", f"{partials[0]} @root.o"))) if partials else " ")
        elif kind < 12:
            how = rng.choice(("if", "if", "unless"))
            test = value() + rng.choice(("", "", " includeZero=true"))
            other = rng.choice(("", tag("", "else") + inner(), tag("", "^") + inner(), tag("else ", f"if {value()}") + inner(), tag("else ", f"if {value()}") + inner() + tag("", "else") + inner()))
            out.append(line() + tag("#", f"{how} {test}") + inner() + other + tag("/", how) + line())
        elif kind == 12: out.append(tag("#", f"eq {value()} {value()}") + inner() + tag("", "else") + inner() + tag("/", "eq"))
        elif kind < 15:
            name = f"v{depth}"
            if rng.random() < .5: head, names2 = f"each {rng.choice(('rows', '@root.rows', '@root.no'))}", ["k", "sub.0", "sub.1", "../s", "this.k", "@root.m"]
            else: head, names2 = f"each {rng.choice(('rows', '@root.rows'))} as |{name} i{depth}|", ["k", "this.k", f"{name}.k", f"i{depth}", f"{name}.sub.0"] + [n for n in names if n[0] in "vi"]
            out.append(line() + tag("#", head) + inner(names2, loops + 1) + rng.choice(("", tag("", "else") + inner())) + tag("/", "each") + line())
        elif kind == 15:
            over, key = rng.choice((("o.p", "@key"), ("rows.0.sub", "this")))
            out.append(line() + tag("#", f"each @root.{over}") + inner(["this", key], loops + 1) + tag("/", "each"))
        elif kind == 16: out.append(line() + tag("#", rng.choice(("with @root.o", "with @root.o as |w|", "with @root.nope", "with rows.0"))) + inner(["s", "p.q", "[x y]", "../s", "this.s", "w.s"], loops) + rng.choice(("", tag("", "else") + inner())) + tag("/", "with") + line())
        else: out.append("{{{{raw}}}}{{s}} {{{{/raw}}}}")
    return "".join(out)


def _tidy(text):
    # 本物は、タグの後ろに空白だけが残って終わる最後の行を、タグだけの行とみなさない。
    return re.sub(r"(\}\})[ \t]+$", r"\1", text)


def handlebars():
    data = json.dumps(_HANDS, ensure_ascii=False)
    names = ["s", "e", "f", "m", "n", "t", "z", "o.p.q", "o/s", "o.[x y]", "rows.0.k", "rows.[1].k", "this.s", "./s"]
    # 字下げつきの部品。本物は、行を占めない部品も字下げし、eq などの出力は字下げしない。
    for _ in range(600):
        row = "".join(rng.choice(("a", "b c\n", "\n", "{{s}}", "{{#if t}}\n x\n{{/if}}\n", "{{s}}\n", "{{#each no}}{{/each}}")) for _ in range(rng.randrange(1, 6)))
        a = rng.choice(("a\n", "", "{{#each rows}}\n")) + rng.choice(("  ", "\t", " ")) + rng.choice(("{{> row}}\n", "{{~> row}}\n", "{{> row}}\r\n"))
        if "each" in a: a += "{{/each}}"
        yield {"op": "handlebars", "a": data, "ss": ["main", a + "end", "row", _tidy(row)]}
    for _ in range(6000):
        n = rng.choice((0, 0, 0, 1, 2))
        a = _hands(3, names, 0, ["row"])
        # n の 4 は、壊れているかもしれない印。
        if rng.random() < .15: a, n = mutated(a, "{}#/~\\ as|"), n | 4
        yield {"op": "handlebars", "a": data, "n": n, "ss": ["main", _tidy(a), "row", _tidy(_hands(1, ["s", "h", "@root.m"], 0, []))]}


def pretty():
    def doc(depth):
        kind = rng.randrange(14 if depth else 5)
        if kind < 3: return ["t" + rng.choice(("a", "bc", "word", "日本", "é", "x y", "", "longer-word"))]
        if kind < 5: return [rng.choice("lllbbh")]
        if kind < 8: return several(depth - 1)
        if kind < 10: return several(depth - 1) + ["g"]
        if kind == 10: return several(depth - 1) + [f"n{rng.choice((2, 4, 1, -2))}"]
        if kind == 11:
            # 本物は、何も描かない Align でも、その直前の改行の字下げを変えてしまう。
            inner = several(depth - 1)
            while not any(x[0] in "lbh" or x[0] == "t" and len(x) > 1 for x in inner): inner = several(depth - 1)
            return inner + ["a"]
        # 本物は、印や y の中が改行で終わると、その次のものまで中に入れてしまう。
        closed = lambda: several(depth - 1) + ["tz", "c2"]
        if kind == 12: return closed() + [f"m{rng.choice('pqr')}"]
        return closed() + closed() + ["y"] if rng.random() < .5 else several(depth - 1) + several(depth - 1) + ["e"]

    def several(depth):
        parts = [doc(depth) for _ in range(rng.randrange(1, 5))]
        between = rng.choice(([], [], ["l"], ["t, "], ["t,", "l", "c2"])) if len(parts) > 1 else []
        return [x for part in parts for x in part] + between + [f"{'j' if between else 'c'}{len(parts)}"]
    for _ in range(12000):
        yield {"op": "pretty", "ss": several(rng.randrange(1, 5)), "n": rng.choice((0, 5, 10, 10, 20, 30, 80))}


def diagnostic():
    lines = ["fn main() {", "    let x = 1;", "", "}", "    // note", "\tfoo(bar, baz)", "        日本語 = é", "  a", "let value: Vec<String> = make(1, 2);", "{", "  )", "e\u0301 x\x1b y", "/// doc", " " * 34 + "deep(1)"]
    label = lambda: rng.choice(("", "here", "expected `u8`, found `str`", "a", "x y"))

    def excerpt(long):
        rows = [rng.choice(lines) for _ in range(rng.choice((1, 2, 3, 5, 8, 14)))]
        if long: rows = [" " * rng.choice((0, 4, 30)) + "word " * rng.randrange(1, 40) for _ in rows[:3]]
        source = "".join(r + rng.choice(("\n", "\n", "\n", "\r\n")) for r in rows)
        if rng.random() < .3: source = source[:-1].rstrip("\r")
        first = rng.choice((1, 1, 1, 7, 95, 9998))
        size = lambda k: len(source[:k].encode())
        labels = []
        for _ in range(rng.choice((0, 1, 1, 1, 2, 2, 3, 4)) if not long else 1):
            at = rng.randrange(len(source) + 1)
            to = min(len(source), at + rng.choice((0, 1, 3, 3, 6, 10, 40, rng.randrange(200))))
            # 改行の直後で終わる範囲は、その次の行まで示す。本物は、その行番号の桁数を数えない。
            while to and source[to - 1] == "\n" and len(str(first + source[:to].count("\n"))) > len(str(first)): at, to = min(at, to - 1), to - 1
            labels.append((size(at), size(max(at, to)), rng.choice((0, 0, 0, 1, 1, 2)), label()))
        return source, first, labels

    def tangled(source, labels):
        """本物が、重なる範囲に同じ深さを付けて、左の線を取り違えるもの。"""
        data = source.encode()
        line = lambda k: min(data[:k].count(b"\n"), max(0, len(source.splitlines()) - 1))
        ranges = sorted((line(a), -line(b), a, b) for a, b, kind, _ in labels if kind < 2 and line(a) < line(b))
        meet = lambda a, b: a[0] <= -b[1] and b[0] <= -a[1]
        depth = [1] * len(ranges)
        for i, a in enumerate(ranges):
            for j in range(i):
                if not meet(a, ranges[j]):
                    if a in ranges[j:i]: return True
                    break
                depth[j] += a != ranges[j]
        return any(meet(ranges[i], ranges[j]) and ranges[i] != ranges[j] and depth[i] == depth[j] for i in range(len(ranges)) for j in range(i))

    for k in range(8000):
        ops, ss, xs = "", [], [140 if k % 4 else rng.choice((20, 40, 60))]
        for group in range(rng.choice((1, 1, 1, 2, 3))):
            ops += "g"
            ss += [rng.choice(("mismatched types", "two\nlines", "", "日本")) if group else rng.choice(("mismatched types", "two\nlines", "tab\there\x1b", "日本")), rng.choice(("", "E0308"))]
            xs.append(rng.randrange(5))
            for _ in range(rng.choice((0, 1, 1, 2, 3))):
                op = rng.choice("cccn@")
                ops += op
                if op == "n": ss.append(rng.choice(("a note", "two\nlines\n\nmore"))); xs.append(rng.randrange(5)); continue
                if op == "@": ss.append("src/other.rs"); xs += [rng.randrange(200), rng.randrange(1, 50)]; continue
                source, first, labels = excerpt(k % 4 == 0)
                while tangled(source, labels): source, first, labels = excerpt(False)
                ss += [source, rng.choice(("src/main.rs", "src/main.rs", "日.rs", ""))] + [x[3] for x in labels]
                xs += [first, int(rng.random() < .2), len(labels)] + [n for x in labels for n in x[:3]]
        yield {"op": "diagnostic", "a": ops, "ss": ss, "xs": xs, "n": rng.randrange(4) if k % 2 else 0}


_IRREGULAR = "ox man woman die yes foot eave goose tooth quiz mouse louse axis tie pie oxen men women dice yeses feet eaves geese teeth quizzes mice lice axes ties pies".split()


def _odd_plural(a):
    # 本物は、一語のときだけ例外を見る。(m|l)ouse と [^ch][ieo][ln]ey は、blouse や smiley まで巻き込む。
    w = a.rsplit("_")[-1]
    return w in _IRREGULAR or re.search(r"[ml](ous|ic)e$|[ieo][ln]ey$|ices$|^.$|^sis$|taxis$|children$|axis$|^person$|^(us|ese)$", w) or (a != w and (w in _WORDS))


def _odd_singular(a):
    # 本物は、o・v・t の付く規則で捕まえた 1 文字を落とし、頭の語も落とす。us や is で終わる単数形も削る。
    w = a.rsplit("_")[-1]
    return w in _IRREGULAR or re.search(r"(oes|ves|[ti]a|us|uses|ices|[ml]ice|zzes|(mov|cook|[aeiouy])ies|i|a|ae|im|eaux|as|eses?|ese|people|children)$", w) \
        or (a != w and (w in _WORDS or re.search(r"(sis|ses|series|status|statuses|databases|shoes|alias|aliases)$", w))) or w in ("s", "es", "ies")


def _odd_address(c):
    # 本物は、幅に満たない最後の行の番地を数えずに桁数を決める。
    width, limit, offset = c["xs"][0], c["xs"][3], c["xs"][4]
    n = min(len(c["p"]), limit) if c["n"] & 8 else len(c["p"])
    digits = lambda a: 2 * max(2, (a.bit_length() + 7) // 8)
    return width and n and digits(offset if n < width else n - width + offset) != digits(offset + (n - 1) // width * width)


SAME = {
    # 本物は数と文字の組を飛ばすので順序が推移しない。こちらは数を後ろに置く。本物は 32 ビットに収まらない数も文字として扱う。
    "version": lambda c, r, b: r.startswith("mixed") or re.search(r"\d{10}", c["a"] + c["b"]) is not None,
    # 閉じ括弧まで読んでから諦めるか、\ だけを残して読み直すかの違い。
    "unescaper": lambda c, r, b: re.search(r"\\u\{[^}]*\\[^}]*\}", c["a"]) is not None,
    # 空の変数の :- と、~ の直後の変数は、POSIX に合わせる。
    "shellexpand": lambda c, r, b: "${E:-" in c["a"] or c["a"].startswith("~$"),
    # こちらは、みんな や рф のような最上位の名前、path のない #、大文字の HTTP を受け、U+3000 などの空白で切る。本物は、方式のない名前の前の U+00A0 も名前に入れる。
    "linkify": lambda c, r, b: re.search(r"\.[^\x00-\x7f]|\.\w[^\x00-\x7f]|[\x85\u3000]|HTTP|[^\s/]#|://#", c["a"]) is not None or (c["n"] & 4 and "\xa0" in c["a"]),
    # こちらは、道の無いタグを読むときに断り、@index などにも書式を付けられる。
    "tinytemplate": lambda c, r, b: (b == "syntax" or r == "error") and re.search(r"\{\s*-?\s*-?\s*[|}]|(if|in|with)\s*-?\s*\}" if b == "syntax" else r"@\w+\s*\|", c["a"]) is not None,
    # 本物は、空の行にも字下げの空白を残す。
    "pretty": lambda c, r, b: len({re.sub(r" +(?=(‹\w:|›)*(\n|$))", "", re.sub(r"‹\w:›", "", x)) for x in (r, b)}) == 1,
    # 本物は、部品の空の行を字下げしないことがあり、~ とタグの間が空白だけのとき、効き目が先のタグの後ろまで残る。壊れた書き方では、断るかどうかが食い違うことがある。
    "handlebars": lambda c, r, b: re.sub(r"[ \t]+\n", "\n", r) == re.sub(r"[ \t]+\n", "\n", b)
        or c.get("n", 0) & 4 and bool({r, b} & {"syntax", "error"} or "[object" in r) or any(re.search(r"~\}\}(\s*\{\{|[^{]*\{\{!)|\{\{![^}]*~\}\}", t) for t in c["ss"]),
    "inflector.plural": lambda c, r, b: _odd_plural(c["a"]),
    "inflector.singular": lambda c, r, b: _odd_singular(c["a"]),
    "pretty_hex": lambda c, r, b: _odd_address(c),
    # 本物は、改行命令の直後を行頭と見なさない。引数の中の引用符と空の引数もそのまま書く。
    "roff": lambda c, r, b: 3 in c["xs"] or any(k == 5 and (not s or '"' in s) for k, s in zip(c["xs"], c["ss"])) or any(s.endswith("\n") or not s for s in c["ss"]),
}

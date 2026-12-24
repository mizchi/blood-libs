"""文字列の加工・表示・雛形"""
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
    source = (Path(__file__).resolve().parents[3] / "crates/num_format_data.blood").read_text()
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
    "inflector.plural": lambda c, r, b: _odd_plural(c["a"]),
    "inflector.singular": lambda c, r, b: _odd_singular(c["a"]),
    "pretty_hex": lambda c, r, b: _odd_address(c),
    # 本物は、改行命令の直後を行頭と見なさない。引数の中の引用符と空の引数もそのまま書く。
    "roff": lambda c, r, b: 3 in c["xs"] or any(k == 5 and (not s or '"' in s) for k, s in zip(c["xs"], c["ss"])) or any(s.endswith("\n") or not s for s in c["ss"]),
}

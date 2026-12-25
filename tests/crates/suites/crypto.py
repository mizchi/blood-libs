"""暗号・ハッシュ・符号化"""
from cases import mutated, octets, rng, string

SIZES = {"aes": (16, 24, 32), "des": (8,), "tdes": (16, 24), "twofish": (16, 24, 32), "blowfish": (4, 8, 16, 23, 56)}


def cipher():
    for _ in range(300):
        for name, sizes in SIZES.items():
            wide = 16 if name in ("aes", "twofish") else 8
            for mode in ("ecb", "cbc", "cbc-pair", "ctr", "cfb", "cfb-open", "cmac"):
                yield {"op": "cipher", "a": name, "b": mode, "p": [*rng.randbytes(rng.choice(sizes))], "q": rng.choice([[*rng.randbytes(wide)], [255] * wide]), "r": octets(70)}
            for mode in ("ecb-open", "cbc-open"):
                yield {"op": "cipher", "a": name, "b": mode, "p": [*rng.randbytes(rng.choice(sizes))], "q": [*rng.randbytes(wide)], "r": [*rng.randbytes(rng.randrange(5) * wide)]}


def key_wrap():
    for _ in range(1500):
        key, n = [*rng.randbytes(rng.choice((16, 24, 32)))], rng.choice((0, 0, rng.randrange(1, 999)))
        yield {"op": "kw", "p": key, "r": [*rng.randbytes(8 * rng.randrange(2, 9))], "n": n}
        yield {"op": "kwp", "p": key, "r": octets(50, 1), "n": n}


def ccm():
    for _ in range(1500):
        key, tag, nonce = rng.choice(((16, 4, 7), (16, 8, 13), (24, 10, 13), (32, 16, 12), (32, 12, 11)))
        extra = octets(40) if rng.random() < .98 else [7] * 65300
        yield {"op": "ccm", "p": [*rng.randbytes(key)], "q": [*rng.randbytes(nonce)], "r": octets(70), "s": extra, "xs": [tag], "n": rng.choice((0, 0, rng.randrange(1, 999)))}


def gcm_siv():
    for _ in range(1500):
        yield {"op": "gcm_siv", "p": [*rng.randbytes(rng.choice((16, 32)))], "q": [*rng.randbytes(12)], "r": octets(90), "s": octets(40), "n": rng.choice((0, 0, rng.randrange(1, 999)))}


def salsa20():
    for _ in range(1000):
        key = [*rng.randbytes(32)]
        yield {"op": "salsa20", "p": key, "q": [*rng.randbytes(8)], "r": octets(200)}
        yield {"op": "secretbox", "p": key, "q": [*rng.randbytes(24)], "r": octets(200), "n": rng.choice((0, 0, rng.randrange(1, 999)))}


def hashes():
    for size in range(700):
        yield {"op": "hashes", "p": [*rng.randbytes(size)], "n": rng.choice((0, rng.randrange(1 << 32)))}


def bcrypt():
    from string import ascii_letters
    known = ["$2a$04$N9qo8uLOickgx2ZMRZoMye", "$2y$05$" + "." * 22]
    for _ in range(40):
        password = [*string(ascii_letters + "あ é", 90).encode()] if rng.random() < .9 else octets(20)
        yield {"op": "bcrypt", "p": password, "q": [*rng.randbytes(16)], "n": rng.choice((3, 4, 4, 5))}
    # 正しい組は PHP や OpenBSD の試験で知られているもの。
    for password, digest in (("U*U", "$2a$05$CCCCCCCCCCCCCCCCCCCCC.E5YPO9kmyuRGyh0XouQYb4YMJKvyOeW"),
                             ("U*U*", "$2a$05$CCCCCCCCCCCCCCCCCCCCC.VGOzA784oUp/Z0DY336zx7pLYAy0lwK"),
                             ("", "$2a$06$DCq7YPn5Rq63x1Lad4cll.TV4S6ytwfsfvkgY8jIucDrjc8deX1s.")):
        for p in (password, password + "x"):
            for h in (digest, digest.replace("$2a", "$2y"), digest[:-1], digest + "a", digest.replace("$2a", "$3a"), digest.replace("$0", "$9")):
                yield {"op": "bcrypt.verify", "p": [*p.encode()], "a": h}


DIGITS = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def bech32():
    known = ["BC1QW508D6QEJXTDG4Y5R3ZARVARY0C5XW7KV8F3T4", "bc1p0xlxvlhemja6c4dqv22uapctqupfhlxm9h8z3k2e72q4k9hcz7vqzk5jj0", "tb1qrp33g0q5c5txsp9arysrx4k6zdkfs4nce4xj0gdcccefvpysxf3q0sl5k7",
             "bc1pw508d6qejxtdg4y5r3zarvary0c5xw7kw508d6qejxtdg4y5r3zarvary0c5xw7kt5nd6y", "BC1SW50QGDZ25J", "bc1zw508d6qejxtdg4y5r3zarvaryvaxxpcs", "a12uel5l", "A1LQFN3A", "?1v759aa", "split1checkupstagehandshakeupstreamerranterredcaperredlc445v",
             "abcdef1qpzry9x8gf2tvdw0s3jn54khce6mua7lmqqqxw", "11llllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllllludsr8"]
    for _ in range(1500):
        yield {"op": "bech32.encode", "a": rng.choice(("bc", "tb", "BC", "aB", "a1b", "", "ы", string("abc!~1 ", 9))), "p": octets(60), "n": rng.randrange(2)}
        s = rng.choice(known)
        s = rng.choice((s, s.upper(), mutated(s, DIGITS + "bi1B")))
        yield {"op": "bech32.decode", "a": s}
        yield {"op": "bech32.segwit", "a": s}
        yield {"op": "bech32.segwit", "a": rng.choice(("bc", "tb", "BC", "aB")), "n": rng.choice((0, 1, 16, 17)), "p": [*rng.randbytes(rng.choice((1, 2, 20, 32, 40, 41)))]}


def z85():
    for _ in range(3000):
        yield {"op": "z85", "p": octets(20)}
        # 先頭の # は端数の印と紛れるので、誤りの種類までは比べない。
        yield {"op": "z85.decode", "a": rng.choice((string("0123456789abcdefghijklmnopqrstuvwxyzABC.-:+=^!/*?&<>()[]{}@%$", 3) * 5, "#" * rng.randrange(1, 5) + string("0129az.@", 4), "HelloWorld", "HelloW##rl", "HelloWor\"d", "%%%%%"))}


MARKS = "079fFbBcCvVtThkKZzmMuU"


def multibase():
    for _ in range(4000):
        yield {"op": "multibase", "a": rng.choice(MARKS), "p": rng.choice((octets(20), [0] * rng.randrange(4) + octets(9)))}
        mark = rng.choice(MARKS + "x")
        letters = {"0": "01", "7": "01234567", "9": "0123456789", "f": "09afAF", "F": "09afAF", "h": "ybndrfg8Y"}.get(mark, "ABCabc0123456789+/-_zZvV")
        yield {"op": "multibase.decode", "a": mark + string(letters, 12) + "=" * rng.choice((0, 0, 0, 1, 2, 3, 4, 6))}
        yield {"op": "varint", "xs": [rng.getrandbits(rng.randrange(1, 65)) for _ in range(3)], "p": [rng.choice((0, 1, 127, 128, 255, 129)) for _ in range(rng.randrange(12))]}
        size = rng.randrange(30)
        yield {"op": "multihash", "p": [rng.choice((0x12, 0x13, 0x1e, 0xb0)), *([0xe4, 2] if rng.random() < .1 else []), size, *rng.randbytes(max(0, size + rng.choice((0, 0, 0, 1, -1))))]}
        yield {"op": "base62", "xs": [rng.getrandbits(rng.randrange(1, 65)) for _ in range(3)], "a": string("019AZaz" if rng.random() < .9 else "09-", 12)}


def totp():
    for _ in range(1000):
        yield {"op": "totp", "p": octets(70, 16), "n": rng.randrange(1 << 34), "xs": [rng.randrange(3), rng.choice((6, 7, 8)), rng.choice((30, 60, 1)), rng.randrange(70), rng.randrange(3)],
               "a": string("Ex ample:", 6).replace(":", "") if rng.random() < .8 else "", "b": "alice@example.com" + string("a&?日%", 5)}


def ulid():
    from string import ascii_uppercase
    for _ in range(3000):
        text = "".join(rng.choice("0123456789ABCDEFGHJKMNPQRSTVWXYZ") for _ in range(26))
        text = rng.choice("01234567") + text[1:]
        yield {"op": "ulid", "xs": [rng.getrandbits(64), rng.choice((rng.getrandbits(64), (1 << 64) - 1))], "a": rng.choice((text, text.lower(), mutated(text, ascii_uppercase + "0é")))}


def nanoid():
    for _ in range(1000):
        letters = "".join(rng.sample("abcdefghijklmnopqrstuvwxyz0123456789", rng.randrange(1, 37)))
        yield {"op": "nanoid", "a": letters, "n": rng.randrange(1, 40), "p": [*range(256)] if rng.random() < .1 else [0, *rng.randbytes(999)]}


def bip39():
    from pathlib import Path
    text = (Path(__file__).resolve().parents[3] / "pkgs/bip39/bip39_data.blood").read_text()
    words = [w for line in text.splitlines() if line.startswith('    "') for w in line.strip(' ",').split()]
    phrases = ["abandon " * 11 + "about", "legal winner thank year wave sausage worth useful legal winner thank yellow", "zoo " * 11 + "wrong"]
    for _ in range(300):
        guess = " ".join(rng.choice(words) for _ in range(rng.choice((12, 12, 15, 24, 11, 27))))
        yield {"op": "bip39", "p": [*rng.randbytes(rng.choice((16, 20, 24, 28, 32, 15, 36)))], "a": rng.choice((guess, rng.choice(phrases), rng.choice(phrases).replace("a", "b", 1)))}
    for phrase in phrases:
        yield {"op": "bip39.seed", "a": phrase.strip(), "b": rng.choice(("", "TREZOR", "㍍ガバヴァぱばぐゞ"))}


def quoted_printable():
    for _ in range(4000):
        text = [*"".join(rng.choice(("a", "b ", " ", "\t", "=", "é", "日", "\r\n", "\n", "\r", "word " * rng.randrange(20), "x" * rng.randrange(80))) for _ in range(rng.randrange(12))).encode()]
        yield {"op": "quoted_printable", "p": text, "n": rng.randrange(2)}
        yield {"op": "quoted_printable.decode", "p": [*"".join(rng.choice(("a", " ", "=3D", "=e9", "=\r\n", "\r\n", "=4x", "=zz", "=\t \r\n", "xyz")) for _ in range(rng.randrange(12))).encode() + rng.choice((b"", b"="))]}


def mail_word():
    for _ in range(3000):
        text = string("日本é😀ab", 60) or "é"
        yield {"op": "mail_word", "a": text if not text.isascii() else text + "é", "n": rng.randrange(80)}
        yield {"op": "mail_word.pair", "a": string("日本é😀ab =?_-", 60).lstrip(), "n": rng.randrange(80)}

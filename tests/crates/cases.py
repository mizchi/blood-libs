"""入力を作る部品。乱数は suite ごとに名前で種をまくので、いつも同じ入力になる。"""
import random

rng = random.Random()


def nums(most, top=9):
    return [rng.randrange(top) for _ in range(rng.randrange(most + 1))]


def string(alphabet, most):
    return "".join(rng.choice(alphabet) for _ in range(rng.randrange(most + 1)))


def octets(most, least=0):
    return [*rng.randbytes(rng.randrange(least, most + 1))]


def mutated(s, alphabet, most=2):
    """s を少しだけ壊す。正しい入力の近くにある誤りを試すため。"""
    chars = [*s]
    for _ in range(rng.randrange(1, most + 1)):
        at = rng.randrange(len(chars) + 1)
        chars[at:at + rng.randrange(3)] = [rng.choice(alphabet) for _ in range(rng.randrange(3))]
    return chars if isinstance(s, list) else "".join(chars)

"""V-PREFIX: lossless variable-rate prefix coding; doublets are stuffing.
Simulation for the public C17 puzzle only. No dependency on checker or texts.
"""
import random

NAME = "V-PREFIX"
MOD = 29
PARAMS = {"p0": 86 / 12955}
HIDDEN = "none; all inserted holds are visible and every payload prefix is self-delimiting"
EXPANSION = (1 - PARAMS["p0"]) * 29 / 31  # asymptotic input runes per output


def encipher(P, seed):
    rng = random.Random(seed)
    # Same runway as C11; extend in the unlikely event rejection consumes it.
    K = [rng.randrange(29) for _ in range(6 * len(P))]
    j = 0

    def take(radix):
        nonlocal j
        while True:
            if j == len(K):
                K.append(rng.randrange(29))
            k = K[j]
            j += 1
            if k < radix:
                return k

    C = []
    for i, p in enumerate(P):
        x = (int(p) + take(29)) % 29
        if not i:
            C.append(x)
            continue
        # 0..26 use one digit; the escape 27 uses a second digit.
        # Its low bit specifies which of 27/28. Randomize the redundant part.
        digits = (x,) if x < 27 else (27, 2 * rng.randrange(14) + x - 27)
        for a in digits:
            while rng.randrange(12955) < 86:
                C.append(C[-1])
            d = 1 + (a + take(28)) % 28
            C.append((C[-1] + d) % 29)
    return {"C": C, "K": K, "plain": list(P), "state": None, "mod": MOD}


def oracle_decode(C, K, state):
    if not C:
        return {"plain_idx": []}
    P = [(C[0] - K[0]) % 29]
    it = iter(K[1:])

    def take28():
        while True:
            k = next(it)
            if k < 28:
                return k

    deltas = iter((c - a) % 29 for a, c in zip(C, C[1:]) if c != a)
    try:
        while True:
            d = next(deltas)
            shift = next(it)
            x = (d - 1 - take28()) % 28
            if x == 27:
                x += (next(deltas) - 1 - take28()) % 2
            P.append((x - shift) % 29)
    except StopIteration:
        # A wrong key may end on an incomplete escape. Return its decoded prefix.
        return {"plain_idx": P}


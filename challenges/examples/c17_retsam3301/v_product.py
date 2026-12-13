"""V-PRODUCT: fixed-rate feedback in the multiplicative group of F_29.
Simulation for the public C17 puzzle only. No dependency on checker or texts.
"""
import random

NAME = "V-PRODUCT"
MOD = 29
PARAMS = {"p0": 86 / 12955}
HIDDEN = "indices of zero products rewritten as nonzero increments"
EXPANSION = 1.0


def encipher(P, seed):
    rng = random.Random(seed)
    # Standard C11 panel runway. Only the first n cells are needed by this cipher.
    K = [rng.randrange(29) for _ in range(6 * len(P))]
    C, rewritten = [], []
    prev = 0
    for i, p in enumerate(P):
        x = (int(p) + K[i]) % 29
        if i == 0:
            C.append(x)
        else:
            d = ((prev or 1) * x) % 29
            if d == 0 and rng.randrange(12955) >= 29 * 86:
                d = rng.randrange(1, 29)
                rewritten.append(i)
            C.append((C[-1] + d) % 29)
        prev = x
    return {"C": C, "K": K, "plain": list(P), "state": rewritten, "mod": MOD}


def oracle_decode(C, K, state):
    changed = set(state)
    P, x = [], 0
    for i, c in enumerate(C):
        if not i:
            x = c
        else:
            d = 0 if i in changed else (c - C[i - 1]) % 29
            x = d * pow(x or 1, -1, 29) % 29
        P.append((x - K[i]) % 29)
    return {"plain_idx": P}


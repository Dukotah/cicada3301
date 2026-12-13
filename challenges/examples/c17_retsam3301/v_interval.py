"""V-INTERVAL: two-input joint integer transport onto observed increments.
Simulation for the public C17 puzzle only. No dependency on checker or texts.
"""
import random

NAME = "V-INTERVAL"
MOD = 29
PARAMS = {"p0": 86 / 12955}
HIDDEN = "per-block inverse-cell rank; no mask or encoding dither"
EXPANSION = 1.0


def encipher(P, seed):
    rng = random.Random(seed)
    K = [rng.randrange(29) for _ in range(6 * len(P))]
    C = [(int(P[0]) + K[0]) % 29] if P else []
    rank = []
    for i in range(1, len(P), 2):
        b = min(2, len(P) - i)
        # Little-endian joint input, big-endian output: each pair looks ahead.
        x = sum(((int(P[i + j]) + K[i + j]) % 29) * 29**j for j in range(b))
        active = [rng.randrange(12955) >= 86 for _ in range(b)]
        n, m = 29**b, 28**sum(active)
        y = (m * x + rng.randrange(m)) // n
        rank.append(x - (n * y) // m)
        for retain in active:
            if retain:
                m //= 28
                digit, y = divmod(y, m)
                C.append((C[-1] + digit + 1) % 29)
            else:
                C.append(C[-1])
    return {"C": C, "K": K, "plain": list(P), "state": rank, "mod": MOD}


def oracle_decode(C, K, state):
    P = [(C[0] - K[0]) % 29] if C else []
    for i in range(1, len(C), 2):
        b = min(2, len(C) - i)
        m, y = 1, 0
        for j in range(i, i + b):
            d = (C[j] - C[j - 1]) % 29
            if d:
                m *= 28
                y = y * 28 + d - 1
        x = (29**b * y) // m + state[(i - 1) // 2]
        for j in range(b):
            x, digit = divmod(x, 29)
            P.append((digit - K[i + j]) % 29)
    return {"plain_idx": P}


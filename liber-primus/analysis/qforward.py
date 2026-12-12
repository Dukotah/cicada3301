"""qforward: the quadgram-order forward marginal over the honest/repair automaton.

K-INST-36's instrument, as a module so the sweeps' confirmation stage can call it.  Given a ciphertext, a periodic key and
the rune-quadgram table, return the mean log likelihood of the ciphertext summed over every honest/repair path, where an
honest move decodes the rune under the key and advances the key one step, and a repair move re-reads the previous ciphertext
rune as this plaintext rune and advances the key two (K-COR-20, K-COR-79).  A beam over states keeps the 29^3 plaintext
contexts affordable; B = 300 and B = 1200 agree on both solved pages, and `beam_ok` checks that on the caller's own data.
"""
import math

N = 29
Q = 0.002

__all__ = ["forward_marginal", "beam_ok", "N", "Q"]


def forward_marginal(c, key, QLOG, beam=300, q=Q):
    """mean log P(ciphertext | key), summed over honest and repair paths"""
    L = len(key)
    w_hon, w_rep = math.log(1.0 - q / N), math.log(q / N)
    states = {(0, 0, 0, 0): 0.0}
    logs = []
    for i, cv in enumerate(c):
        new = {}
        for (kp, a, b, cc), sc in states.items():
            p = (cv - key[kp % L]) % N
            v = sc + QLOG[a * N ** 3 + b * N ** 2 + cc * N + p] + w_hon
            k = ((kp + 1) % L, b, cc, p)
            if v > new.get(k, -1e18):
                new[k] = v
            if i and cv != c[i - 1]:
                pr = (c[i - 1] - key[kp % L]) % N
                v2 = sc + QLOG[a * N ** 3 + b * N ** 2 + cc * N + pr] + w_rep
                k2 = ((kp + 2) % L, b, cc, pr)
                if v2 > new.get(k2, -1e18):
                    new[k2] = v2
        top = sorted(new.items(), key=lambda t: -t[1])[:beam]
        m = top[0][1]
        logs.append(m)
        states = {k: v - m for k, v in top}
    return (sum(logs) + math.log(sum(math.exp(v) for v in states.values()))) / max(1, len(c) - 3)


def beam_ok(c, key, QLOG, beams=(300, 1200)):
    vals = [forward_marginal(c, key, QLOG, beam=b) for b in beams]
    return max(vals) - min(vals) < 1e-6, vals

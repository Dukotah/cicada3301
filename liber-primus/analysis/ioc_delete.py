"""Does anything survive V-DELETE? Oracle-drift test: IoC of the visible plaintext.

Deleting 18.7% of symbols breaks every 4-gram, so quadgram scoring cannot see this
construction (lane_delete.py: 0.314 correct vs 0.311 wrong).  Lag-1/lag-2 coincidence is
gap tolerant: 0.813^2 = 66% of adjacent pairs survive, so IoC should still separate a
correct key from a wrong one.  This measures that separation with the deletion mask given
(oracle), because the question here is how much information the channel leaks at all.
"""
import random, sys
import lane_delete as LD

N = 29
rng = random.Random(7)
stream = LD._m.english_stream(60000)

def ioc(seq):
    from collections import Counter
    if len(seq) < 2: return 0.0
    c = Counter(seq)
    return sum(v*(v-1) for v in c.values()) / (len(seq)*(len(seq)-1))

for ln in (400, 1200):
    A, B = [], []
    for t in range(4):
        C, K, truth = LD.make_plant(stream, ln, rng)
        WK = [rng.randrange(N) for _ in K]
        A.append(ioc(truth))
        # wrong key, same oracle mask: recompute visible plaintext under WK
        j, cp = 0, None
        wrong = []
        P = stream
        # rebuild: for a wrong key we only need the same *positions*: c_i - WK[pos]
        # positions come from the plant's key pointer, so re-derive via K
        pos, j2 = [], 0
        for idx, c in enumerate(C):
            pos.append(j2)
            j2 += 1
        B.append(ioc([(c - WK[p]) % N for c, p in zip(C, pos)]))
    print(f"L={ln}: IoC visible plaintext correct key {sum(A)/len(A):.4f}  "
          f"wrong key {sum(B)/len(B):.4f}  uniform {1/N:.4f}")

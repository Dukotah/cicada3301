"""Lane 177 -- the interrupter POSITIONS as a channel, not the runes around them.

The book's solved pages use ᚠ as a null/interrupter, and every lane here models that as a skip inside the cipher.  What
has never been read is the *positions* themselves: if the author placed 458 interrupters rather than sprinkling them,
the gaps between them are numbers, and "the numbers are the direction" points at exactly that.  The corpus is 13 136
runes; the interrupter gaps are a derived sequence of ~458 values, which is long enough for the scorer to separate
English from noise with a wide margin (lane 172 measured -4.24 readable against -7.30 noise at 620 runes).

Channels read, each as rune indices and scored:
  gaps            g_i = p_{i+1} - p_i
  gaps - 1        the number of runes *between* two interrupters
  positions       p_i mod 29
  second diff     g_{i+1} - g_i mod 29
  gaps mod 10     as rune-numerals 0..9

Null: the same number of interrupters placed uniformly at random in a stream of the same length (200 draws), and the
observed gap sequence shuffled (200 draws).  A real channel would stand above both; a placement rule that is merely
non-uniform would stand above the first and not the second, which is why both are reported.
"""
import sys, random
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
from lp import gematria as G, score as SC

N = 29
Q = SC.default()
BASE = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/data/"
def pages_of(path):
    out = []
    for chunk in open(path, encoding="utf-8").read().split("%"):
        out.append("".join(ch for ln in chunk.strip().splitlines() for ch in ln if G.is_rune(ch)))
    return [p for p in out if p]
C = G.runes_to_indices("".join(pages_of(BASE + "krisyotam_runes.txt")))
n = len(C)
POS = [i for i, c in enumerate(C) if c == 0]
GAPS = [POS[i + 1] - POS[i] for i in range(len(POS) - 1)]
print("stream %d runes, %d interrupters, %d gaps" % (n, len(POS), len(GAPS)))
print("gap stats: min %d, median %d, mean %.1f, max %d"
      % (min(GAPS), int(sorted(GAPS)[len(GAPS)//2]), sum(GAPS) / len(GAPS), max(GAPS)))

def as_runes(vals, mod=N, shift=0):
    return G.indices_to_translit([(v + shift) % mod % N for v in vals])

def best_read(seq):
    best = (-999, "plain")
    cands = {"plain": seq}
    for k in range(1, N):
        cands["sh%d" % k] = [(x - k) % N for x in seq]
    cands["rev"] = seq[::-1]
    for k, v in cands.items():
        s = Q.score_norm(G.indices_to_translit(v))
        if s > best[0]:
            best = (s, k)
    return best

CH = {}
CH["gaps"] = [g % N for g in GAPS]
CH["gaps-1"] = [(g - 1) % N for g in GAPS]
CH["positions"] = [p % N for p in POS]
CH["positions-1"] = [(p - 1) % N for p in POS]
CH["second_diff"] = [(GAPS[i + 1] - GAPS[i]) % N for i in range(len(GAPS) - 1)]
CH["gaps_mod10"] = [g % 10 for g in GAPS]

print("\n%-14s %-9s %-8s | score  (best reading)" % ("channel", "length", "distinct"))
rows = {}
for name, seq in CH.items():
    sc, how = best_read([x % N for x in seq])
    rows[name] = (sc, how, len(seq), len(set(seq)))
    print("%-14s %-9d %-8d | %.3f  (%s)" % (name, len(seq), len(set(seq)), sc, how))

rng = random.Random(17)
# null A: uniformly random interrupter placement, same count
nullA = []
for _ in range(200):
    ps = sorted(rng.sample(range(n), len(POS)))
    gs = [ps[i + 1] - ps[i] for i in range(len(ps) - 1)]
    nullA.append(best_read([g % N for g in gs])[0])
# null B: shuffle the observed gaps (placement structure kept as multiset, order destroyed)
nullB = []
for _ in range(200):
    gs = GAPS[:]
    rng.shuffle(gs)
    nullB.append(best_read([g % N for g in gs])[0])
for nm, arr in (("A random placement", nullA), ("B shuffled gaps", nullB)):
    mu = sum(arr) / len(arr)
    sd = (sum((x - mu) ** 2 for x in arr) / (len(arr) - 1)) ** 0.5
    print("\nnull %s: mean %.3f sd %.3f max %.3f" % (nm, mu, sd, max(arr)))
    for name in ("gaps", "gaps-1", "second_diff"):
        sc = rows[name][0]
        print("   %-12s %.3f -> z %+.2f" % (name, sc, (sc - mu) / sd))

# is the placement itself uniform?  chi-square of gaps against a geometric expectation
import math
lam = len(POS) / n
bins = [0, 1, 2, 3, 5, 8, 13, 21, 34, 55, 10 ** 9]
obs = [0] * (len(bins) - 1)
for g in GAPS:
    for i in range(len(bins) - 1):
        if bins[i] <= g < bins[i + 1]:
            obs[i] += 1
            break
exp = []
for i in range(len(bins) - 1):
    lo, hi = bins[i], bins[i + 1]
    p = sum(lam * (1 - lam) ** (k - 1) for k in range(max(1, lo), min(hi, 4000)))
    exp.append(p * len(GAPS))
chi = sum((o - e) ** 2 / e for o, e in zip(obs, exp) if e > 0)
df = len([e for e in exp if e > 0]) - 1
print("\nplacement uniformity: chi2 %.1f on %d df; observed %s" % (chi, df, obs))

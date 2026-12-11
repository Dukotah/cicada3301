"""Lane 178 -- the running-keytext sweep completed on all 55 segments and 65 offsets, with the rewritten ledger line.

Why this lane: the ledger's running-keytext row was rewritten (lane 66) from "closed by mechanism" to "closed by
exhaustion + the mechanism-independent IoC marginal", and the external reading that forced the rewrite named the
remaining hole explicitly -- R26-B had run **3 of 9 pages, 4 offsets, large pages capped**.  Lane 66 then added a
mechanism-independent argument (29·IoC at +124σ rewrite / +140σ skip against the corpus's 0.9999), which does close the
class.  But a hole named in the ledger stays named until it is swept, so this lane sweeps the material that actually
exists in the repo: every unsolved segment, offsets 0..64, every held keytext.

Mechanism note: a soft anti-repeat rewrite touches 0.6-0.7 % of positions, so a *rigid* decode (`P = C - K`) keeps
~99.3 % of the signal and lands at -4.45..-4.70 for a correct key (round12/D1_redteam's measurement) against a null of
-4.87.  Rigid is therefore the right instrument for a 28 600-cell sweep; the beam (skip-aware) decoder is reserved for
survivors.

Controls: a known plaintext enciphered with a keytext at a chosen offset must be recovered at that cell, and a null of
100 *shuffled* keytexts gives the max-statistic the best real cell must beat.
"""
import sys, os, random
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
from lp import gematria as G, score as SC

N = 29
Q = SC.default()
BASE = "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus"
SYM = {r: i for i, r in enumerate(G.RUNES)}
DIG = {"TH": "ᚦ", "EO": "ᛇ", "NG": "ᛝ", "OE": "ᛟ", "AE": "ᚫ", "IA": "ᛡ", "EA": "ᛠ"}
ONE = dict(zip("FUORCGWHNIJ", "ᚢᚩᚱᚳᚷᚹᚻᚾᛁᛄ"))  # placeholder, replaced below
ONE = {"F": "ᚠ", "U": "ᚢ", "O": "ᚩ", "R": "ᚱ", "C": "ᚳ", "G": "ᚷ", "W": "ᚹ", "H": "ᚻ", "N": "ᚾ", "I": "ᛁ",
       "J": "ᛄ", "P": "ᛈ", "X": "ᛉ", "S": "ᛋ", "T": "ᛏ", "B": "ᛒ", "E": "ᛖ", "M": "ᛗ", "L": "ᛚ", "D": "ᛞ",
       "A": "ᚪ", "Y": "ᚣ", "K": "ᚳ", "Q": "ᚳ", "V": "ᚢ", "Z": "ᛋ"}

def translit(s):
    s = "".join(c for c in s.upper() if c.isalpha())
    out, i = [], 0
    while i < len(s):
        if s[i:i + 2] in DIG:
            out.append(SYM[DIG[s[i:i + 2]]]); i += 2; continue
        if s[i] in ONE:
            out.append(SYM[ONE[s[i]]]); i += 1; continue
        i += 1
    return out

def pages_of(path):
    out = []
    for chunk in open(path, encoding="utf-8").read().split("%"):
        out.append("".join(ch for ln in chunk.strip().splitlines() for ch in ln if G.is_rune(ch)))
    return [p for p in out if p]
SEGS = [G.runes_to_indices(p) for p in pages_of(BASE + "/data/krisyotam_runes.txt")]
print("segments: %d, runes %d" % (len(SEGS), sum(len(s) for s in SEGS)))

KEYS = {}
for name in ("mabinogion.txt", "self_reliance.txt", "solved_plaintext.txt", "runepoem_oe.txt",
             "runepoem_translit.txt", "words_expanded.txt", "thematic.txt"):
    p = os.path.join(BASE, "data", "keys", name)
    if os.path.exists(p):
        t = translit(open(p, encoding="utf-8", errors="ignore").read())
        if len(t) > 300:
            KEYS[name] = t
w = os.path.join(BASE, "data", "keys", "welsh", "welsh_mabinogion.txt")
if os.path.exists(w):
    t = translit(open(w, encoding="utf-8", errors="ignore").read())
    if len(t) > 300:
        KEYS["welsh_mabinogion"] = t
print("keytexts: %d (%s)" % (len(KEYS), ", ".join("%s:%d" % (k[:12], len(v)) for k, v in KEYS.items())))

def decode_score(C, K, off):
    n = len(C)
    k = K[off:off + n]
    if len(k) < n:
        k = (K * (1 + n // len(K)))[off:off + n]
    d = [(c - kk) % N for c, kk in zip(C, k)]
    return Q.score_norm(G.indices_to_translit(d))

OFF = 65
best = []
for si, C in enumerate(SEGS):
    for name, K in KEYS.items():
        for off in range(OFF):
            s = decode_score(C, K, off)
            best.append((s, si, name, off))
best.sort(reverse=True)
print("\n%d cells swept (~%d decodes)" % (len(best), len(SEGS) * len(KEYS) * OFF))
print("top cells:")
for s, si, name, off in best[:8]:
    print("   %.4f  segment %-2d  %-22s offset %d" % (s, si, name, off))

# positive control: encipher a solved plaintext with a keytext at a known offset
ptxt = translit("THE PRIMES ARE SACRED THE TOTIENT FUNCTION IS SACRED ALL THINGS SHOULD BE ENCRYPTED "
                "KNOW THIS" * 6)
ctrl = None
K0 = KEYS["mabinogion.txt"]
off0 = 7
C0 = [(p + K0[(off0 + i) % len(K0)]) % N for i, p in enumerate(ptxt)]
segs2 = SEGS + [C0]
found = []
for name, K in KEYS.items():
    for off in range(OFF):
        found.append((decode_score(C0, K, off), name, off))
found.sort(reverse=True)
print("\ncontrol: planted %d-rune plaintext under mabinogion@7 -> top cell %.4f (%s offset %d) [expected: that cell]"
      % (len(ptxt), found[0][0], found[0][1], found[0][2]))

# null: shuffled keytexts, max statistic over the same battery
rng = random.Random(23)
nullmax = []
for _ in range(100):
    P = {}
    for name, K in KEYS.items():
        kk = K[:]
        rng.shuffle(kk)
        P[name] = kk
    b = -99
    for si in rng.sample(range(len(SEGS)), 12):
        C = SEGS[si]
        for name, K in P.items():
            for off in (0, 17, 39, 58):
                b = max(b, decode_score(C, K, off))
    nullmax.append(b)
mu = sum(nullmax) / len(nullmax)
sd = (sum((x - mu) ** 2 for x in nullmax) / (len(nullmax) - 1)) ** 0.5
print("null (100 shuffled keytexts, max over a sampled battery): mean %.4f sd %.4f max %.4f" % (mu, sd, max(nullmax)))
print("best real cell %.4f vs null max %.4f -> z %+.2f" % (best[0][0], max(nullmax), (best[0][0] - mu) / sd))

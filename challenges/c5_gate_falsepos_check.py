"""C5 gate audit: is the C5 finish line passable on chance streams? (issue #19)

    python challenges/c5_gate_falsepos_check.py <submission.py> [n_flukes] [draws]

Builds n_flukes chance streams with this repo's own c5_t7_mechanism.flat_filter, rejection
sampled until the T7 statistic reaches the real stream's +0.380, and scores the submission
against each one with the checker's own fit rule and evidence ratio. Carcey's pre-registered
control (#19) reported 15/20 with his own reimplementation of the battery; this reproduces it
from the checker's code at 17/20, median ratio 21.29 (20 flukes, 1000 draws, seed 9001).

Conditioning here is on T7 alone, not on T7 and S3 = 0 as in #19, so the null is slightly
broader than his. Note the nulls are selected on the outcome: this says a mechanism cannot be
told from chance given T7, NOT that T7 is chance.
"""
import os, sys, numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUB = sys.argv[1]
K = int(sys.argv[2]) if len(sys.argv) > 2 else 20
DRAWS = int(sys.argv[3]) if len(sys.argv) > 3 else 1000

sys.path.insert(0, os.path.join(REPO, "challenges"))
os.chdir(REPO)
import c5_t7_mechanism as C5
import _common as C

x, page = C.unsolved_stream()
gen = C.load_module(SUB).generate

real = C5.stats(x, page)
print(f"real LP2 T7 = {real['T7_gap_ac1']:.3f}")

# model + flat reference draws: independent of which observation we score against
print(f"simulating {DRAWS} submission draws ...", flush=True)
sims = C5.simulate(gen, page, DRAWS, 3301, x.shape)
print(f"simulating {DRAWS} flat-filter reference draws ...", flush=True)
flat = C5.simulate(C5.flat_filter, page, DRAWS, 3302, x.shape)
scale = {k: float(np.std([s[k] for s in flat])) for k, _ in C5.STATS}
keys = [k for k, _ in C5.STATS]


def score(obs):
    fits, worst = True, 1.0
    for k in keys:
        v = np.array([s[k] for s in sims])
        p = min(1.0, 2 * min(np.sum(v >= obs[k]) + 1, np.sum(v <= obs[k]) + 1) / (len(v) + 1))
        fits &= p >= 0.05
        worst = min(worst, p)
    ev, evf = C5.evidence(sims, obs, scale), C5.evidence(flat, obs, scale)
    return fits, worst, (ev / evf if evf > 0 else float("inf"))


f, w, r = score(real)
print(f"\nREAL LP2        fits={f}  min p={w:.3f}  ratio={r:.2f}  -> {'MEETS' if f and r >= 3 else 'no'}")

print(f"\nbuilding {K} chance streams with T7 >= 0.380 (our flat_filter, rejection sampled)", flush=True)
rng = np.random.default_rng(9001)
met = 0
ratios = []
for i in range(K):
    tries = 0
    while True:
        tries += 1
        y = C5.flat_filter(rng, page)
        o = C5.stats(y, page)
        if o["T7_gap_ac1"] >= 0.380:
            break
    f, w, r = score(o)
    ratios.append(r)
    met += bool(f and r >= 3)
    print(f"fluke {i+1:2d}  tries={tries:5d}  n_sites={o['n_sites']:.0f}  T7={o['T7_gap_ac1']:.3f}"
          f"  fits={int(f)}  min p={w:.3f}  ratio={r:7.2f}  {'MEETS' if f and r >= 3 else ''}", flush=True)

print(f"\nmeets C5 finish line on {met}/{K} chance streams; median ratio {np.median(ratios):.2f}")

"""Lane 455: the aligned key with a small unknown offset - pages that start a rune or two in.

K-INST-70 excludes a key that restarts at every page top, and K-INST-69 excludes unknown offsets up to
eighty runes.  Between them lies the obvious compromise: the encipherer restarted the key on every page
but not always at the first rune - the first word of a page might have been set before the key began.
If the offsets are small, the phase problem that costs runes in K-INST-69 does not arise: a block has
to choose among five offsets, not among L, and the whole corpus still pools.

So the aligned M step is wrapped in an EM that may move each block by 0 to k runes, with k=4.  Power is
a corpus-scale plant whose per-block offsets are drawn from the same small window; the nulls are the
usual two shuffles.  Lengths run from 7 to 250, since pooling is still corpus-wide.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_451_em_shared_key as l451  # noqa: E402
import lane_452_soft_em as l452  # noqa: E402

N = 29
IDX = l384.IDX
PATH = os.path.join(HERE, "lane_455_small_offset.json")
logq = l451.model()
lex = l452.lex
KS = 4
LENGTHS = [7, 10, 12, 15, 20, 25, 30, 40, 60, 80, 120, 160, 200, 250]


def m_step(blocks, offs, L):
    groups = [[] for _ in range(L)]
    for b, o in zip(blocks, offs):
        r = (np.arange(len(b)) + int(o)) % L
        for cls in range(L):
            sel = b[r == cls]
            if len(sel):
                groups[cls].append(sel)
    idx = np.arange(N)
    key = np.empty(L, dtype=np.int64)
    for cls in range(L):
        vals = np.concatenate(groups[cls]) if groups[cls] else np.zeros(0, dtype=np.int64)
        cnts = np.bincount(vals, minlength=N).astype(float)
        ll = np.array([np.dot(cnts, logq[(idx - k) % N]) for k in range(N)])
        key[cls] = int(np.argmax(ll))
    return key


def small_offsets(blocks, key, k=KS):
    offs = np.zeros(len(blocks), dtype=np.int64)
    total = 0.0
    for j, b in enumerate(blocks):
        pos = np.arange(len(b))
        best = None
        for d in range(k + 1):
            v = float(logq[(b - key[(pos + d) % len(key)]) % N].sum())
            if best is None or v > best[0]:
                best = (v, d)
        offs[j] = best[1]
        total += best[0]
    return total, offs


def run(blocks, L, restarts=4, iters=25, seed=0, k=KS):
    rng = np.random.default_rng(seed)
    best = None
    for _ in range(restarts):
        offs = rng.integers(0, k + 1, size=len(blocks))
        total = -np.inf
        for _ in range(iters):
            key = m_step(blocks, offs, L)
            new_total, offs = small_offsets(blocks, key, k)
            if new_total <= total + 1e-6:
                total = max(total, new_total)
                break
            total = new_total
        if best is None or total > best[0]:
            best = (total, key.copy(), offs.copy())
    return best


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    blocks = [l451.block(p) for p in l451.unsolved()]
    out.setdefault("plant", {})
    for L in (30, 120):
        if str(L) in out["plant"]:
            continue
        pts, key, _, _ = l452.plant_corpus(L, seed=456 + L)
        rng = np.random.default_rng(456 + L)
        offs = rng.integers(0, KS + 1, size=len(pts))
        pl = [(p + key[(np.arange(len(p)) + o) % L]) % N for p, o in zip(pts, offs)]
        total, est, hard = run(pl, L, seed=7)
        rec = dict(L=L, hit=round(l452.hit_rate(est, key), 3), ll=round(float(total), 1),
                   coverage=round(l452.coverage(pl, est, hard), 4),
                   true_coverage=round(float(np.mean(
                       [float(l451.phrase_score(l384.translit(p), lex)["covered"]) for p in pts])), 4))
        out["plant"][str(L)] = rec
        print("plant L=%3d small offsets: key recovered %.2f, coverage %.4f (true %.4f)"
              % (L, rec["hit"], rec["coverage"], rec["true_coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    out.setdefault("corpus", {})
    for L in LENGTHS:
        if str(L) in out["corpus"]:
            continue
        total, key, offs = run(blocks, L, seed=7)
        out["corpus"][str(L)] = dict(L=L, ll=round(float(total), 1), offs_hist=[int(x) for x in np.bincount(offs, minlength=KS + 1)],
                                     coverage=round(l452.coverage(blocks, key, offs), 4))
        print("corpus L=%3d ll=%9.1f offsets=%s coverage=%.4f"
              % (L, total, out["corpus"][str(L)]["offs_hist"], out["corpus"][str(L)]["coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    out.setdefault("null", {})
    for L in LENGTHS:
        if str(L) in out["null"]:
            continue
        rng = np.random.default_rng(9800 + L)
        sh = []
        for b in blocks:
            c = b.copy()
            rng.shuffle(c)
            sh.append(c)
        total, key, offs = run(sh, L, seed=7)
        out["null"][str(L)] = dict(L=L, ll=round(float(total), 1))
        print("null   L=%3d ll=%9.1f" % (L, total), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

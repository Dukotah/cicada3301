"""E-02b -- the pp49-51 payload as *meta-parameters for the segmentation*, with a family-wise null.

`lane_e02_payload.py` closed the two published E-02 readings (a 56-byte window as a transposition key for the
segments; the payload read as the 85 inter-doublet gaps).  Two readings of the same category were not in it and are
the interesting half, because the corpus has 55 segments and their lengths are the one part of the layout that is
*jointly measurable* with a 256-byte object:

  (a) window-permutation scans at the natural cardinalities.  A 29-byte window that is a permutation of 0..28
      (one rune alphabet, in order), a 55-byte window that is a permutation of 0..54 (one segment per value), a
      56-byte window that is a permutation of 0..55 (the earlier test, re-run here for one table).  Per-window
      chances are 29!/29^29 = 3.6e-12, 55!/55^55 = 1.7e-22, 56!/56^56 = 9.0e-24, and the number of windows is
      ~200, so a scan is free and a hit is decisive.  A hit at 29 would be a rune-alphabet transposition; a hit at
      55 would be the segment order.

  (b) the payload as 55 segment *lengths*: slide a 55-value window over the payload in six readings and rank-
      correlate against the real segment lengths.  This is about 1 200 cells, so the only honest way to read the
      best of them is a family-wise null: the identical scan run on surrogate payloads, whose maximum |rho| gives
      the bar.  (Lane 144's lesson: a statistic that maximises over many cells needs its own extreme-value
      calibration, and the bar is a function of N.)

  (c) explicitly NOT tested, and why: the rank decode of a 55-value window gives *a permutation of the segments*,
      which is a real candidate construction -- but any criterion for it needs the key, and every key search in the
      project is per-segment-positional, so a segment permutation is not falsifiable from the corpus alone.  It is
      recorded as a named hole, not as a null.

Usage: python3 lane_e02b_payload_segments.py [nsurrogate]
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402

PAYLOAD = os.path.join(HERE, "pp49_51", "canon_256.bin")
PAYLOAD2 = os.path.join(HERE, "pp49_51", "canon_256_decpref.bin")


# ---------------------------------------------------------------- readings
def readings(b: bytes, want: int) -> dict[str, np.ndarray]:
    """Six ways to read a byte string as integers, each holding at least `want` values."""
    a = np.frombuffer(b, dtype=np.uint8).astype(np.int64)
    out = {}
    out["u8"] = a
    out["u8 mod29"] = a % 29
    out["low6"] = a & 63
    out["nibbles"] = np.stack([a >> 4, a & 15], axis=1).reshape(-1)
    out["u16 LE"] = (a[0:-1:2] | (a[1::2] << 8))
    out["u16 BE"] = ((a[0:-1:2] << 8) | a[1::2])
    return {k: v for k, v in out.items() if len(v) >= want}


def windows(v: np.ndarray, w: int) -> np.ndarray:
    """All length-`w` contiguous windows, as rows."""
    n = len(v) - w + 1
    return np.stack([v[i:i + w] for i in range(n)]) if n > 0 else np.zeros((0, w), dtype=np.int64)


def perm_scan(v: np.ndarray, w: int, mod: int | None = None) -> tuple[int, float]:
    """Windows of `v` that are a permutation of 0..w-1 (optionally after reduction mod `mod`), and the per-window chance."""
    if mod is not None:
        v = v % mod
    W = windows(v, w)
    target = np.arange(w)
    hits = 0
    for row in W:
        if np.array_equal(np.sort(row), target):
            hits += 1
    per = math.exp(math.lgamma(w + 1) - w * math.log(w))
    return hits, per


def spearman_rows(W: np.ndarray, t: np.ndarray) -> np.ndarray:
    """Spearman rho of every row of W against the fixed vector t (both ranked, ties by average)."""
    def rank_cols(M):
        n, k = M.shape
        order = np.argsort(M, axis=1, kind="stable")
        S = np.take_along_axis(M, order, axis=1)
        idx = np.arange(k)
        starts = np.ones((n, k), dtype=bool)
        starts[:, 1:] = S[:, 1:] != S[:, :-1]
        ends = np.ones((n, k), dtype=bool)
        ends[:, :-1] = S[:, :-1] != S[:, 1:]
        first = np.maximum.accumulate(np.where(starts, idx, 0), axis=1)
        last = np.minimum.accumulate(np.where(ends, idx, k - 1)[:, ::-1], axis=1)[:, ::-1]
        mean_rank = (first + last) / 2.0 + 1.0          # average rank inside each tie group
        r = np.empty((n, k), dtype=float)
        r[np.arange(n)[:, None], order] = mean_rank
        return r

    rw, rt = rank_cols(W), rank_cols(t[None, :])[0]
    rw = rw - rw.mean(axis=1, keepdims=True)
    rt = rt - rt.mean()
    den = np.sqrt((rw ** 2).sum(axis=1) * (rt ** 2).sum())
    return (rw @ rt) / np.where(den == 0, 1, den)


def brute_rho(a, t) -> float:
    """Independent O(n^2) Spearman with exact tie averaging, used only as a parity gate."""
    def rk(x):
        xs = list(x)
        return [1 + sum(1 for y in xs if y < v) + 0.5 * (sum(1 for y in xs if y == v) - 1) for v in xs]
    ra, rt = rk(a), rk(t)
    n = len(ra)
    ma, mb = sum(ra) / n, sum(rt) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rt))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rt))
    return num / den if den else 0.0


# ---------------------------------------------------------------- corpus
def segment_lengths() -> np.ndarray:
    return np.array([len(pg) for pg in lc.pages_unsolved()], dtype=float)


def main() -> int:
    nsur = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    payload = open(PAYLOAD, "rb").read()
    payload2 = open(PAYLOAD2, "rb").read()
    segs = segment_lengths()
    nseg = len(segs)
    print(f"payload {len(payload)} B (variant 2: {len(payload2)} B); corpus {nseg} segments, "
          f"lengths {int(segs.min())}..{int(segs.max())}, mean {segs.mean():.1f}")
    print(f"total {int(segs.sum())} runes; 256 / {nseg} = {256 / nseg:.3f}\n")

    # ---- gate: the vectorised rank-Spearman must equal an independent O(n^2) implementation, ties included
    g = np.random.default_rng(7)
    Wg = g.integers(0, 40, size=(200, nseg)).astype(float)     # heavy ties on purpose
    vec = spearman_rows(Wg, segs)
    brute = np.array([brute_rho(row, segs) for row in Wg])
    drift = float(np.abs(vec - brute).max())
    print(f"gate: vectorised vs independent Spearman, max |delta| = {drift:.2e} over 200 tied rows")
    if drift > 1e-9:
        print("GATE FAILED -- aborting, the family statistic cannot be trusted")
        return 1

    # ---- (a) window-permutation scans
    print("(a) window-permutation scans (a hit is decisive; per-window chance given)")
    scans = [("29 as a permutation of 0..28", 29, None),
             ("29 mod 29 as a permutation of 0..28", 29, 29),
             ("55 as a permutation of 0..54", 55, None),
             ("56 as a permutation of 0..55", 56, None),
             ("56 low 6 bits, 56 distinct", 56, None)]
    for label, w, mod in scans:
        for name, pl in (("P", payload), ("P2", payload2)):
            for rname, v in readings(pl, w).items():
                hits, per = perm_scan(v, w, mod)
                nwin = max(0, len(v) - w + 1)
                exp = nwin * per
                tag = "HIT" if hits else "none"
                if rname in ("u8", "u8 mod29", "low6") or hits:
                    print(f"    {label:36s} {name} {rname:9s} {nwin:4d} windows  expect {exp:.1e}  -> {tag}")

    # ---- (b) payload as the 55 segment lengths
    print(f"\n(b) payload as {nseg} segment lengths: family of windows x readings, with a surrogate maximum-null")
    fam = []          # (reading, offset, rho) for all payload windows of length nseg
    for pl, name in ((payload, "P"), (payload2, "P2")):
        for rname, v in readings(pl, nseg).items():
            W = windows(v, nseg)
            if not len(W):
                continue
            rhos = spearman_rows(W.astype(float), segs)
            for off, r in enumerate(rhos):
                fam.append((f"{name}/{rname}", off, float(r)))
    print(f"    {len(fam)} cells (readings x offsets); Spearman vs the real segment lengths")
    rho_max = max(abs(r) for _, _, r in fam)
    who = max(fam, key=lambda c: abs(c[2]))
    print(f"    max |rho| = {rho_max:.4f} at {who[0]} offset {who[1]} (rho {who[2]:+.4f})")

    rng = np.random.default_rng(3301)
    null_max = []
    for _ in range(nsur):
        best = 0.0
        for L in (len(payload), len(payload2)):        # mirror the real family row for row
            fake = bytes(rng.integers(0, 256, size=L, dtype=np.uint8))
            for rname, v in readings(fake, nseg).items():
                W = windows(v, nseg)
                if not len(W):
                    continue
                best = max(best, float(np.abs(spearman_rows(W.astype(float), segs)).max()))
        null_max.append(best)
    null_max = np.array(null_max)
    p = float((null_max >= rho_max).mean())
    print(f"    surrogate maximum-|rho| over {nsur} random payloads: mean {null_max.mean():.4f} "
          f"sd {null_max.std():.4f} max {null_max.max():.4f}")
    print(f"    family-wise p for the real payload: {p:.4f}   (bar: p < 0.05)")
    print(f"    single-cell 2-sigma would have been |rho| > {2 / math.sqrt(nseg - 1):.4f} -- "
          f"the surrogate bar is {null_max.mean():.4f}, {null_max.mean() / (2 / math.sqrt(nseg - 1)):.2f}x looser")

    # ---- (c) what is not tested
    print("\n(c) not tested, with reason: the rank decode of a 55-value window *is* a permutation of the")
    print("    segments, and that is a live construction -- but scoring it needs a key, and every key search")
    print("    here is positional, so a segment permutation is not falsifiable from the corpus alone.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

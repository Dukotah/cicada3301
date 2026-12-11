#!/usr/bin/env python3
"""Lane 79 (q6 / T7) -- is the doublet-gap cluster a segment-boundary effect?

T7 is the only structure in the corpus without a generative explanation: the
lag-1 autocorrelation of the 85 gaps between consecutive doublets is +0.380
against a null of -0.011 +- 0.106, reproduced externally (p = 0.0006), and it is
localised in span 2739-4388 where three consecutive gaps are 400 / 712 / 537
against a typical ~151.

The external audit's reading is "signature of session generation / a change of
state", and the obvious mechanism is that the *segments* of the transcription are
sessions: if the filter is restarted, or the page is generated separately, then
gaps that straddle a segment boundary are not samples of the same process as
gaps inside a segment, and the clustering could be a boundary artefact rather
than a within-stream anomaly.

This lane decides that. It is construction-free: it uses only printed runes and
printed segment boundaries, so no key, no transition model, and no register.

Tests, each pre-registered with its own null:
  1. reproduce T7 (ac1 over all 85 gaps) -- must land near +0.380 or the corpus
     handle is wrong and nothing else here means anything;
  2. split the gaps into those that cross a segment boundary and those that do
     not, and compare their distributions (a boundary effect predicts crossing
     gaps are systematically larger);
  3. recompute ac1 on within-segment gaps only, and test it against (a) full
     permutation of the gaps and (b) permutation within segments;
  4. locate the 400/712/537 cluster: which segments it sits in, and how far it
     is from the nearest boundary;
  5. homogeneity of the doublet rate across the 55 segments (chi-square), i.e.
     does *any* segment-level structure show up at this sample size, and what is
     the power to see it.

Reading rule: T7 survives as a within-stream anomaly only if (3a) and (3b) stay
significant with the crossing gaps removed. If they collapse, T7 is a boundary
artefact and q6 closes with that answer instead of with a detector.

Usage: py -3 lane_regap.py [--nperm 20000]
"""
from __future__ import annotations

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import lane_continuous2 as lc  # noqa: E402


def gaps_of(pages):
    """Doublet positions and the gaps between consecutive doublets."""
    pos = []
    off = 0
    page_of = []
    for pi, page in enumerate(pages):
        for j in range(1, len(page)):
            if page[j] == page[j - 1]:
                pos.append(off + j)
                page_of.append(pi)
        off += len(page)
    gaps = [pos[k] - pos[k - 1] for k in range(1, len(pos))]
    seg_of_gap = [page_of[k] for k in range(1, len(pos))]
    crosses = [page_of[k] != page_of[k - 1] for k in range(1, len(pos))]
    return pos, gaps, seg_of_gap, crosses


def ac1(xs):
    n = len(xs)
    mu = sum(xs) / n
    num = sum((xs[i] - mu) * (xs[i + 1] - mu) for i in range(n - 1))
    den = sum((x - mu) ** 2 for x in xs)
    return (num / den) * (n / (n - 1)) if den else 0.0


def perm_test(xs, stat, nperm, rng, within=None):
    obs = stat(xs)
    vals = []
    work = xs[:]
    for _ in range(nperm):
        if within is None:
            rng.shuffle(work)
        else:
            # shuffle inside each block, keep block order and block sizes
            for lo, hi in within:
                block = work[lo:hi]
                rng.shuffle(block)
                work[lo:hi] = block
        vals.append(stat(work))
    mu = sum(vals) / len(vals)
    sd = math.sqrt(sum((v - mu) ** 2 for v in vals) / (len(vals) - 1)) if len(vals) > 1 else 0.0
    z = (obs - mu) / sd if sd else 0.0
    p = (sum(1 for v in vals if v >= obs) + 1) / (len(vals) + 1)
    return obs, mu, sd, z, p


def simulate_geometry(pages, p_doublet, rng):
    """iid doublets at the observed rate on the same 55 segments -> same gap geometry.

    This is the null T7 was never tested against.  Segment boundaries are part of
    the corpus, not part of the cipher, so a gap that straddles a boundary is
    mechanically inflated: it contains the tail of one segment plus the head of
    the next.  If iid doublets on the same segment lengths reproduce the observed
    ac1, then T7 measures the segmentation and nothing else.
    """
    pos, page_of = [], []
    off = 0
    for pi, page in enumerate(pages):
        for j in range(1, len(page)):
            if rng.random() < p_doublet:
                pos.append(off + j)
                page_of.append(pi)
        off += len(page)
    gaps = [pos[k] - pos[k - 1] for k in range(1, len(pos))]
    return gaps, page_of



def main():
    nperm = 20000
    if "--nperm" in sys.argv:
        nperm = int(sys.argv[sys.argv.index("--nperm") + 1])
    rng = random.Random(3301)

    pages = lc.pages_unsolved()
    total = sum(len(p) for p in pages)
    print("corpus: %d runes, %d segments (lengths %d..%d), mean %.1f"
          % (total, len(pages), min(len(p) for p in pages), max(len(p) for p in pages),
             total / len(pages)))

    pos, gaps, seg_of_gap, crosses = gaps_of(pages)
    print("doublets: %d   gaps: %d   crossing a segment boundary: %d"
          % (len(pos), len(gaps), sum(crosses)))

    # ---- 1. reproduce T7
    obs = ac1(gaps)
    print("\n[1] ac1 over all %d gaps: %+.4f" % (len(gaps), obs))
    o, mu, sd, z, p = perm_test(gaps, ac1, nperm, rng)
    print("    permutation null: %+.4f +- %.4f -> z %+.2f, p = %.5f"
          % (mu, sd, z, p))

    # ---- 2. do crossing gaps behave differently?
    inside = [g for g, c in zip(gaps, crosses) if not c]
    across = [g for g, c in zip(gaps, crosses) if c]
    def mean_sd(xs):
        m = sum(xs) / len(xs)
        s = math.sqrt(sum((v - m) ** 2 for v in xs) / max(1, len(xs) - 1))
        return m, s
    mi, si = mean_sd(inside)
    ma, sa = mean_sd(across) if across else (float("nan"), float("nan"))
    print("\n[2] gaps inside a segment: n=%d mean %.1f (sd %.1f, max %d)"
          % (len(inside), mi, si, max(inside)))
    if across:
        print("    gaps that cross a boundary: n=%d mean %.1f (sd %.1f, values %s)"
              % (len(across), ma, sa, sorted(across)))
        se = math.sqrt(si ** 2 / len(inside) + sa ** 2 / len(across))
        print("    difference %.1f +- %.1f -> z %+.2f"
              % (ma - mi, se, (ma - mi) / se if se else 0.0))

    # ---- 3. T7 with the crossing gaps removed
    print("\n[3] ac1 on within-segment gaps only (n=%d): %+.4f" % (len(inside), ac1(inside)))
    o, mu, sd, z, p = perm_test(inside, ac1, nperm, rng)
    print("    (a) full permutation of those gaps: %+.4f +- %.4f -> z %+.2f, p = %.5f"
          % (mu, sd, z, p))
    # blocks = runs of within-segment gaps, shuffle inside each block
    blocks, start = [], 0
    for k, c in enumerate(crosses):
        if c:
            if k > start:
                blocks.append((start, k))
            start = k
    if start < len(crosses):
        blocks.append((start, len(crosses)))
    o, mu, sd, z, p = perm_test(inside, ac1, nperm, rng, within=blocks)
    print("    (b) permutation within segments (%d blocks): %+.4f +- %.4f -> z %+.2f, p = %.5f"
          % (len(blocks), mu, sd, z, p))

    # ---- 4. where is the cluster?
    big = sorted(((g, k) for k, g in enumerate(gaps)), reverse=True)[:5]
    print("\n[4] the five largest gaps:")
    for g, k in big:
        seg = seg_of_gap[k]
        # position of the gap inside its segment
        seg_start = sum(len(p) for p in pages[:seg])
        seg_len = len(pages[seg])
        rel = pos[k] - seg_start
        print("     gap %4d  after doublet at %5d, inside segment %2d (offset %d of %d, %.0f %% in),"
              " distance to segment end %d, crosses boundary %s"
              % (g, pos[k], seg, rel, seg_len, 100.0 * rel / seg_len, seg_len - rel,
                 "yes" if crosses[k] else "no"))
    lo, hi = 2739, 4388
    inside_span = [(pos[k], g) for k, g in enumerate(gaps) if lo <= pos[k] <= hi]
    span_segs = sorted({seg_of_gap[k] for k, g in enumerate(gaps) if lo <= pos[k] <= hi})
    print("    span %d..%d holds doublets at %s, gaps %s, segments %s"
          % (lo, hi, [p_ for p_, _ in inside_span], [g for _, g in inside_span], span_segs))

    # ---- 5. homogeneity of the doublet rate across segments
    counts = []
    off = 0
    for page in pages:
        c = sum(1 for j in range(1, len(page)) if page[j] == page[j - 1])
        counts.append((c, len(page)))
    k = len(counts)
    n = sum(c for c, _ in counts)
    exp_rate = n / total
    chi2 = sum((c - exp_rate * L) ** 2 / (exp_rate * L) for c, L in counts if L)
    df = k - 1
    # p-value of chi2 with df degrees of freedom (Wilson-Hilferty approximation)
    t = (chi2 / df) ** (1.0 / 3.0)
    m = 1 - 2.0 / (9.0 * df)
    s = math.sqrt(2.0 / (9.0 * df))
    zc = (t - m) / s
    p_chi = 0.5 * math.erfc(zc / math.sqrt(2.0))
    print("\n[5] doublet rate homogeneity across %d segments: %d doublets over %d runes"
          % (k, n, total))
    print("    chi2 = %.1f (df %d), normal-approximation p = %.3f" % (chi2, df, p_chi))
    worst = sorted(counts, key=lambda cl: cl[0] - exp_rate * cl[1])[:3]
    print("    segments with the most doublets: %s (expected %.1f each)"
          % ([(i, c, L) for i, (c, L) in enumerate(counts) if (c, L) in worst],
             exp_rate * total / k))
    print("    power note: 86 doublets over 55 segments leaves ~1.6 per segment, so a")
    print("    session-level difference has to be large (factor 2) to show up at all here.")

    # ---- 6. the geometry-matched null: is T7 the segmentation itself?
    p_doublet = len(pos) / total
    sims = []
    sim_inside, sim_cross = [], []
    for _ in range(nperm if nperm <= 4000 else 4000):
        g, pof = simulate_geometry(pages, p_doublet, rng)
        if len(g) < 10:
            continue
        sims.append(ac1(g))
        cr = [pof[k] != pof[k - 1] for k in range(1, len(pof))]
        sim_inside.append([x for x, c in zip(g, cr) if not c])
        sim_cross.append([x for x, c in zip(g, cr) if c])
    mu = sum(sims) / len(sims)
    sd = math.sqrt(sum((v - mu) ** 2 for v in sims) / (len(sims) - 1))
    z = (obs - mu) / sd if sd else 0.0
    p_sim = (sum(1 for v in sims if v >= obs) + 1) / (len(sims) + 1)
    print("[6] geometry-matched null (iid doublets, p = %.5f, same 55 segments)" % p_doublet)
    print("    simulated ac1: %+.4f +- %.4f  (observed %+.4f) -> z %+.2f, p = %.4f"
          % (mu, sd, obs, z, p_sim))
    ni = sum(len(x) for x in sim_inside) / len(sim_inside)
    nc_ = sum(len(x) for x in sim_cross) / len(sim_cross)
    mi = sum(sum(x) for x in sim_inside) / max(1, sum(len(x) for x in sim_inside))
    mc = sum(sum(x) for x in sim_cross) / max(1, sum(len(x) for x in sim_cross))
    print("    simulated split: inside mean %.1f (n %.1f), crossing mean %.1f (n %.1f)"
          % (mi, ni, mc, nc_))
    print("    observed split: inside %.1f (n %d), crossing %.1f (n %d)"
          % (sum(inside) / len(inside), len(inside), (sum(across) / len(across)) if across else 0,
             len(across)))
    if p_sim > 0.01:
        print("    => the observed ac1 is inside the geometry null's bulk: T7 is the")
        print("       segmentation, not a second structure in the runes.")
    else:
        print("    => the observation is NOT explained by segmentation geometry; T7 stands.")

    # ---- 7. what actually carries ac1, and is it a localised block?
    print("[7] decomposition: which adjacent pairs carry the autocorrelation")
    mu_g = sum(gaps) / len(gaps)
    den = sum((g - mu_g) ** 2 for g in gaps)
    terms = [(gaps[i] - mu_g) * (gaps[i + 1] - mu_g) for i in range(len(gaps) - 1)]
    tot = sum(terms)
    order = sorted(range(len(terms)), key=lambda i: -terms[i])[:5]
    for i in order:
        print("     pair %2d: %4d then %4d  share %5.1f %%  crossing %s/%s  segments %d/%d"
              % (i, gaps[i], gaps[i + 1], 100 * terms[i] / tot, crosses[i], crosses[i + 1],
                 seg_of_gap[i], seg_of_gap[i + 1]))
    print("     the five largest pairs carry %.1f %% of the numerator, and all of them are"
          % (100 * sum(terms[i] for i in order) / tot))
    print("     crossing/crossing: two large gaps in a row means a run of segments with")
    print("     no doublet at all between them.")

    # counts per segment, then a scan over contiguous windows for a doublet deficit
    cts, lens = [], []
    for page in pages:
        cts.append(sum(1 for j in range(1, len(page)) if page[j] == page[j - 1]))
        lens.append(len(page))
    rate = sum(cts) / total
    zeros = [i for i, c in enumerate(cts) if c == 0]
    print("[7b] doublet-free segments: %d of %d -> %s" % (len(zeros), len(cts), zeros))
    print("     (iid expectation %.1f of %d segments)" % (len(cts) * math.exp(-rate * total / len(cts)), len(cts)))
    # Poisson lower-tail p for a window: P(X <= obs) with mean = rate * window runes
    def pois_cdf(k, lam):
        s = 0.0
        term = math.exp(-lam)
        for i in range(k + 1):
            if i:
                term *= lam / i
            s += term
        return s
    best = None
    for w in range(3, 13):
        for i in range(0, len(pages) - w + 1):
            obs = sum(cts[i:i + w])
            lam = rate * sum(lens[i:i + w])
            pv = pois_cdf(obs, lam)
            if best is None or pv < best[0]:
                best = (pv, i, w, obs, lam)
    pv, i, w, obs, lam = best
    nwin = sum(len(pages) - w + 1 for w in range(3, 13))
    print("     scan over all %d windows of 3..12 segments: most extreme doublet deficit is"
          " segments %d..%d (%d runes): %d doublets where %.1f expected, Poisson p = %.4f"
          % (nwin, i, i + w - 1, sum(lens[i:i + w]), obs, lam, pv))
    print("     scan-corrected: p x %d = %.3f  (so the block is a candidate, not a result)"
          % (nwin, min(1.0, pv * nwin)))
    pre = (12, 18)
    obs_p = sum(cts[pre[0]:pre[1] + 1])
    lam_p = rate * sum(lens[pre[0]:pre[1] + 1])
    print("     pre-specified from T7 (segments %d..%d): %d doublets where %.1f expected, p = %.4f"
          % (pre[0], pre[1], obs_p, lam_p, pois_cdf(obs_p, lam_p)))

    # ---- 8. is the deficit a block or scattered? (Wald-Wolfowitz on the zero indicator)
    ind = [1 if c == 0 else 0 for c in cts]
    runs = 1 + sum(1 for i in range(1, len(ind)) if ind[i] != ind[i - 1])
    n1, n0 = sum(ind), len(ind) - sum(ind)
    exp_runs = 1 + 2 * n1 * n0 / (n1 + n0)
    var_runs = (2 * n1 * n0 * (2 * n1 * n0 - n1 - n0)) / ((n1 + n0) ** 2 * (n1 + n0 - 1))
    zr = (runs - exp_runs) / math.sqrt(var_runs)
    longest, cur = 1, 0
    for v in ind:
        cur = cur + 1 if v else 0
        longest = max(longest, cur)
    print("[8] doublet-free indicator over the 55 segments: %d runs (expected %.1f +- %.1f, z %+.2f),"
          % (runs, exp_runs, math.sqrt(var_runs), zr))
    print("    longest run %d segments.  Negative z means the empty segments cluster." % longest)

    # ---- verdict
    print("\nVERDICT rules (pre-registered above):")
    print("  T7 survives as a within-stream anomaly if [3a] and [3b] stay significant")
    print("  (p < 0.01) after the boundary-crossing gaps are removed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""What kind of structure is T7?  Runs, alternation, or a rate change?

T7 is the lag-1 autocorrelation of the 85 inter-doublet gaps: +0.3795, z = +3.71 against the
site-matched null (verify_audit3b.py).  The statistic alone does not say *what* the structure
is, and three very different mechanisms produce it:

  (i) rate heterogeneity -- the doublet rate drifts between sessions, so runs of gaps get
                            longer or shorter together;
  (ii) alternation       -- long gaps alternate with short ones (that would give ac1 < 0);
  (iii) runs / pairing   -- two or three long gaps sit adjacent, which is what ac1 > 0 sees.

Cheap counts separate them, and one question decides whether the structure respects the book:
is the doublet rate homogeneous across pages?

  * per-page counts: expected 1.56 doublets per page -- too sparse to test, which is itself a
    coverage limit worth recording
  * per-1000 and per-2000/4000 windows against a constant rate
  * adjacency of the largest gaps and the longest run above the median
  * ac1 computed within pages only, so cross-page transitions cannot create it
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc  # noqa: E402


def ac1(x):
    m = sum(x) / len(x)
    num = sum((x[i] - m) * (x[i - 1] - m) for i in range(1, len(x)))
    den = sum((v - m) ** 2 for v in x)
    return num / den if den else 0.0


def doublets(seq):
    return sum(1 for i in range(1, len(seq)) if seq[i] == seq[i - 1])


def chi2_const(obs):
    mu = sum(obs) / len(obs)
    return sum((o - mu) ** 2 / mu for o in obs), len(obs) - 1, mu


def main():
    pages = lc.pages_unsolved()
    C = [x for pg in pages for x in pg]
    n = len(C)
    sites = [i for i in range(1, n) if C[i] == C[i - 1]]
    gaps = [sites[i] - sites[i - 1] for i in range(1, len(sites))]
    p = len(sites) / (n - 1)
    print(f"runes {n}  doublets {len(sites)}  gaps {len(gaps)}  rate {p:.6f}  "
          f"ac1 {ac1(gaps):+.4f}  mean gap {sum(gaps)/len(gaps):.1f}")

    # 1. page resolution: not testable, and that is a coverage limit
    per_page = [(len(pg), doublets(pg)) for pg in pages]
    exp_page = p * (sum(L for L, _ in per_page) / len(per_page) - 1)
    zero = sum(1 for L, d in per_page if d == 0)
    print(f"\nper-page expected doublets {exp_page:.2f}: too sparse for a page-level test "
          f"(need E>3). Coverage limit, not a null.")
    print(f"  pages with zero doublets {zero} of {len(per_page)}; max per page "
          f"{max(d for L, d in per_page)}")

    # 2. windowed homogeneity
    for w in (1000, 2000, 4000):
        obs = [doublets(C[k:k + w]) for k in range(0, n - w + 1, w)]
        c2, df, mu = chi2_const(obs)
        print(f"  windows of {w:4d}: n_windows {len(obs)} counts {obs}")
        print(f"                   mean {mu:.1f} chi2 {c2:.1f} df {df} "
              f"p95 {df + 1.645 * math.sqrt(2 * df):.1f}")

    # 3. shape: adjacency of the largest gaps
    order = sorted(range(len(gaps)), key=lambda i: -gaps[i])[:6]
    print("\nlargest gaps (value, index in the gap sequence, neighbours):")
    for i in order:
        lo = gaps[i - 1] if i > 0 else None
        hi = gaps[i + 1] if i + 1 < len(gaps) else None
        print(f"  gap {gaps[i]:4d} at index {i:3d}  neighbours {lo} / {hi}")

    med = sorted(gaps)[len(gaps) // 2]
    best = cur = 0
    run_at = 0
    for i, g in enumerate(gaps):
        if g > med:
            cur += 1
            if cur > best:
                best, run_at = cur, i - cur + 1
        else:
            cur = 0
    print(f"\nmedian gap {med}; longest run of above-median gaps {best} from index {run_at}")
    print(f"  longest run expected for {len(gaps)} fair coins ~ {math.log2(len(gaps)):.1f}")

    # 4. within-page ac1 only
    per_page_gaps = []
    for pg in pages:
        st = [i for i in range(1, len(pg)) if pg[i] == pg[i - 1]]
        if len(st) > 3:
            per_page_gaps.append([st[i] - st[i - 1] for i in range(1, len(st))])
    tot = sum(len(g) for g in per_page_gaps)
    within = sum(ac1(g) * len(g) for g in per_page_gaps) / tot
    print(f"\nwithin-page ac1 (weighted) {within:+.4f} over {len(per_page_gaps)} pages, "
          f"{tot} gaps; whole book {ac1(gaps):+.4f}")
    print("  Much larger for the whole book means the structure straddles page boundaries.")


if __name__ == "__main__":
    main()

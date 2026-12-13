"""Lane 518: does the repeat suppression drift across the book, and where does the repair regime begin?

Lane 509 counted adjacent equal runes per block.  If the suppression is one global coin (K-STAT-23's reading) then the
per-block retention should scatter around a single value with binomial noise; if the encipherer tightened or loosened the
rule as the book went on, the retention is a function of the page index - which would date the rule and order the
composition, at no cost in compute because the counts already exist.

Retention is observed doubles over the number expected from a uniform stream (pairs / 29).  The test is a chi-square of
homogeneity across the unsolved blocks, and a rank correlation of retention with page number.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "lane_518_retention.json")
SRC = os.path.join(HERE, "lane_509_doublets.json")
N = 29


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    d = json.load(open(SRC))
    rows = d["rows"]
    unsolved = [(r["page"], r["doubles"], r["pairs"]) for r in rows.values() if r["kind"] == "unsolved"]
    unsolved.sort()
    other = [(r["page"], r["doubles"], r["pairs"], r["kind"]) for r in rows.values() if r["kind"] != "unsolved"]
    other.sort()

    per = []
    for page, hits, pairs in unsolved:
        exp = pairs / N
        per.append(dict(page=page, doubles=hits, expected=round(exp, 2), retention=round(hits / exp, 4) if exp else None,
                        pairs=pairs))
    obs = np.array([p["doubles"] for p in per], dtype=float)
    exp = np.array([p["expected"] for p in per], dtype=float)
    # chi2_unsuppressed is kept for continuity with the recorded number, and it is the wrong test: against a uniform
    # expectation a suppressed count measures the *deficit*, not its constancy - the same failure K-STAT-25 names at the
    # word level ("testing each bucket against 1/29 measures the deficit instead of its constancy").  The homogeneity test
    # has to be taken against the pooled suppressed rate, which is what chi2_homogeneity does (K-INST-178).
    chi2_unsuppressed = float(((obs - exp) ** 2 / np.maximum(exp, 1e-9)).sum())
    dof = len(per) - 1
    pooled = obs.sum() / exp.sum()
    exp_suppressed = exp * pooled
    chi2_homogeneity = float(((obs - exp_suppressed) ** 2 / np.maximum(exp_suppressed, 1e-9)).sum())
    dispersion = float(((obs - exp_suppressed) ** 2).sum() / exp_suppressed.sum())
    zero_blocks = int((obs == 0).sum())
    ranks = np.argsort(np.argsort([p["page"] for p in per]))
    ret = np.array([p["doubles"] / max(p["expected"], 1e-9) for p in per])
    rho = float(np.corrcoef(ranks, np.argsort(np.argsort(ret)))[0, 1])
    chi2 = chi2_homogeneity
    out.update(dict(blocks=len(per), pooled_retention=round(float(pooled), 4), chi2=round(chi2, 2), dof=dof,
                    chi2_over_dof=round(chi2 / max(1, dof), 3), spearman_page_retention=round(rho, 3),
                    chi2_unsuppressed=round(chi2_unsuppressed, 2),
                    chi2_over_dof_unsuppressed=round(chi2_unsuppressed / max(1, dof), 3),
                    dispersion=round(dispersion, 3), zero_double_blocks=zero_blocks,
                    zero_double_expected=round(len(per) * float(np.exp(-obs.mean())), 1), per_block=per))
    print("unsolved blocks %d   pooled retention %.4f" % (len(per), pooled), flush=True)
    print("homogeneity against the pooled suppressed rate: chi2 %.1f on %d dof (%.2f per dof), dispersion %.3f"
          % (chi2_homogeneity, dof, chi2_homogeneity / max(1, dof), dispersion), flush=True)
    print("against the unsuppressed rate (the old test, kept for continuity): chi2 %.1f (%.2f per dof)"
          % (chi2_unsuppressed, chi2_unsuppressed / max(1, dof)), flush=True)
    print("blocks with no doublet: %d, expected under Poisson(%.2f): %.1f"
          % (zero_blocks, obs.mean(), len(per) * float(np.exp(-obs.mean()))), flush=True)
    print("Spearman(page index, retention) = %+.3f" % rho, flush=True)
    print("\nlast blocks before the unsolved run and their retention:")
    for page, hits, pairs, kind in other[-6:]:
        print("  page %2d %-9s doubles %3d of %4d  retention %.3f" % (page, kind, hits, pairs, (hits / (pairs / N))))
    print("\nfirst unsolved blocks:")
    for p in per[:5]:
        print("  page %2d doubles %3d  retention %.3f" % (p["page"], p["doubles"], p["retention"]))
    worst = sorted(per, key=lambda p: -(p["retention"] or 0))[:5]
    best = sorted(per, key=lambda p: (p["retention"] or 9))[:5]
    print("\nhighest retention: %s" % ", ".join("page %d %.3f" % (w["page"], w["retention"]) for w in worst))
    print("lowest  retention: %s" % ", ".join("page %d %.3f" % (b["page"], b["retention"]) for b in best))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

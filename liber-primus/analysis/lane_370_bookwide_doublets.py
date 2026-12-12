"""Is the adjacent-repeat suppression a property of the body's cipher, or of the book's writing system?

The body carries 86 doublets in 12 955 pairs (0.664%) where a flat stream gives about one in twenty-nine (3.4%), a
fivefold deficit, and this map has built its repair model on it (K-COR-16, K-COR-68, K-EX-18).  The solved pages settle
what kind of rule it is.  If they also suppress repeats - at their own English and their own cipher's expectation -
the rule is book-wide and belongs to the writing system, and any decoder of the body must model it.  If they do not,
suppression belongs to the body's cipher specifically, which is a structural difference to add to the three already
recorded.  The comparison is exact because the solved pages' mechanisms are known: cleartext rates are English's, the
atbash pages are English permuted (so unchanged), and the Vigenere pages give English minus a fixed-shift mixture.
"""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

STD = m277.STD
IDX = m277.IDX
SOLVED = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 73}
SOLVED_LABELS = ("01.jpg", "03.jpg", "05.jpg", "06.jpg", "14.jpg", "73.jpg")


def doublets(seq):
    return sum(1 for i in range(1, len(seq)) if seq[i] == seq[i - 1])


def main():
    # the body, from the master blocks the map uses
    pages = m277.parse_master()
    body_seqs = [[IDX[ch] for ch in p] for n, p in enumerate(pages, start=1)
                 if len(p) >= 40 and n not in SOLVED]
    body = [x for s in body_seqs for x in s]
    b_obs = doublets(body)
    b_exp = (len(body) - 1) / 29.0
    out = {"body": {"runes": len(body), "doublets": b_obs, "expected_flat": round(b_exp, 1),
                    "ratio": round(b_obs / b_exp, 3)}}
    print("body: %d doublets of %d pairs, expected %.1f, ratio %.3f"
          % (b_obs, len(body) - 1, b_exp, b_obs / b_exp), flush=True)

    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    rows = {}
    for label in SOLVED_LABELS:
        page = corpus.page_by_label(label)
        if not page:
            continue
        seq = [IDX[ch] for ch in page["runes"] if ch in IDX]
        if len(seq) < 20:
            continue
        obs = doublets(seq)
        exp = (len(seq) - 1) / 29.0
        rows[label] = {"runes": len(seq), "doublets": obs, "expected_flat": round(exp, 1),
                       "ratio": round(obs / exp, 3) if exp else None}
        print("%-8s %3d runes  %2d doublets  expected %5.1f  ratio %s" %
              (label, len(seq), obs, exp, rows[label]["ratio"]), flush=True)
    out["solved_pages"] = rows

    # the same on the solved pages read through their own cipher removed, where that is exact (atbash pages)
    atb = {}
    for label in ("01.jpg", "06.jpg"):
        page = corpus.page_by_label(label)
        seq = [(28 - IDX[ch]) % 29 for ch in page["runes"] if ch in IDX]
        atb[label] = {"runes": len(seq), "doublets": doublets(seq)}
        print("plaintext under atbash %-7s %d doublets in %d" % (label, atb[label]["doublets"], len(seq)),
              flush=True)
    out["atbash_plaintext"] = atb
    with open(os.path.join(m264.LP, "analysis", "lane_370_bookwide_doublets.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

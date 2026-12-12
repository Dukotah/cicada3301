"""Does the F rune mark word starts in the unsolved body, the way the solved pages' interrupters hint?

K-COR-74 left one positional hint: on 03.jpg four of the seven chosen interrupters immediately follow a word separator
against one of nine rejected F runes.  If that is a rule of the encipherer it must also be visible in the body, where it
would be a crib - it would say something about where words begin, which is the one thing a decoder of a flat stream
would most like to know.  This measures it directly on the body's own text with its separators intact, and it does it
for all twenty-nine rune classes rather than for F alone, because with twenty-nine classes a single elevated class is
worth nothing unless it stands out from the spread the others show.  Word boundaries are preserved by the cipher
(K-STR-01), so the measurement is well posed.
"""
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

STD = m277.STD
IDX = m277.IDX
SEPS = "•⁘⁜"
SOURCE = ("relikd_p0-2.txt", "relikd_p3-7.txt", "relikd_p8-14.txt", "relikd_p15-22.txt", "relikd_p23-26.txt",
          "relikd_p27-32.txt", "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt")


def load_body():
    chunks = []
    for name in SOURCE:
        path = os.path.join(m264.LP, "data", "sources", name)
        chunks.append(open(path, encoding="utf-8").read())
    return "".join(chunks)


def measure(text):
    after_sep = Counter()
    total = Counter()
    prev_was_sep = False
    first_in_word = 0
    for ch in text:
        if ch in SEPS:
            prev_was_sep = True
            continue
        if ch not in IDX:
            continue
        total[ch] += 1
        if prev_was_sep:
            after_sep[ch] += 1
            first_in_word += 1
        prev_was_sep = False
    return total, after_sep, first_in_word


def main():
    body = load_body()
    total, after_sep, first = measure(body)
    n = sum(total.values())
    base = first / n if n else 0.0
    rows = {}
    for ch in STD:
        c = total[ch]
        rows[ch] = {"runes": c, "after_sep": after_sep[ch],
                    "rate": round(after_sep[ch] / c, 3) if c else None,
                    "enrichment": round((after_sep[ch] / c) / base, 3) if c and base else None}
    ranked = sorted((r["enrichment"], ch) for ch, r in rows.items() if r["enrichment"] is not None)
    out = {"body_runes": n, "first_in_word": first, "baseline_rate": round(base, 4),
           "F": rows[STD[0]], "top": ranked[-5:], "bottom": ranked[:3],
           "all": {NAMES: rows[ch] for NAMES, ch in zip(
               ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E",
                "M", "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"], STD)}}
    print(json.dumps({k: v for k, v in out.items() if k != "all"}, ensure_ascii=False, indent=1), flush=True)
    print("F: %s" % json.dumps(rows[STD[0]]), flush=True)

    # the solved pages, for the same statistic under the interrupters that are known
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    solved = {}
    for label in ("03.jpg", "14.jpg", "05.jpg"):
        page = corpus.page_by_label(label)
        t, a, f = measure(page["runes"])
        nn = sum(t.values())
        b = f / nn if nn else 0
        solved[label] = {"runes": nn, "baseline": round(b, 4),
                         "F_rate": round(a[STD[0]] / t[STD[0]], 3) if t[STD[0]] else None,
                         "F_count": t[STD[0]]}
    out["solved_pages"] = solved
    print("solved:", json.dumps(solved, ensure_ascii=False), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_366_f_positions.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

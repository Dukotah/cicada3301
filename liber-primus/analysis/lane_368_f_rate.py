"""If an interrupter is a bare plaintext F, the body's F rate is a test of whether the body uses the rule at all.

Lane 367 reads 03.jpg's seven interrupters straight off the page: five of them land exactly where the sentence needs an
F ("THE END O F ALL", "BUT F OR", "WHO F IND", "SEL F") and both of 14.jpg's do the same ("O F THE CIRCUM F ERENCE").
So on those pages the encipherer writes the plaintext F as a bare rune that consumes no key step, and the reader
restores it.  That has a measurable consequence wherever the rule is present: the ciphertext's F count becomes the sum
of the page's plaintext F's and the F's that fall out of the arithmetic, so its rate sits above the flat 1/29 = 0.0345.
Where the rule is absent the rate sits at the arithmetic level.  This measures the F rate page by page over the whole
book and compares it with the three calibration points: the flat prediction, the book's own plaintext F rate from its
clear pages, and the two solved Vigenere pages where the split is known exactly.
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
FLAT = 1 / 29.0
SOLVED = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 73}


def main():
    pages = m277.parse_master()
    rows = []
    for n, text in enumerate(pages, start=1):
        if len(text) < 40:
            continue
        c = Counter(text)
        f = c[STD[0]]
        rows.append({"block": n, "n": len(text), "F": f, "rate": round(f / len(text), 4),
                     "z_vs_flat": round((f / len(text) - FLAT) / (FLAT * (1 - FLAT) / len(text)) ** 0.5, 2),
                     "class": "solved" if n in SOLVED else "body"})
    body = [r for r in rows if r["class"] == "body"]
    out = {"flat": round(FLAT, 4), "blocks": len(rows), "body_blocks": len(body),
           "body_F": sum(r["F"] for r in body), "body_runes": sum(r["n"] for r in body),
           "body_rate": round(sum(r["F"] for r in body) / sum(r["n"] for r in body), 4),
           "body_z": round((sum(r["F"] for r in body) / sum(r["n"] for r in body) - FLAT) /
                           (FLAT * (1 - FLAT) / sum(r["n"] for r in body)) ** 0.5, 2),
           "top_body": sorted(body, key=lambda r: -r["z_vs_flat"])[:6],
           "bottom_body": sorted(body, key=lambda r: r["z_vs_flat"])[:3],
           "solved_rows": [r for r in rows if r["class"] == "solved"]}
    print(json.dumps({k: v for k, v in out.items() if k not in ("top_body", "bottom_body")},
                     ensure_ascii=False, indent=1), flush=True)
    print("highest body z:", [(r["block"], r["n"], r["F"], r["rate"], r["z_vs_flat"]) for r in out["top_body"]],
          flush=True)
    print("lowest body z:", [(r["block"], r["n"], r["F"], r["rate"], r["z_vs_flat"]) for r in out["bottom_body"]],
          flush=True)

    # the clear pages give the book's own plaintext F rate, which is what a bare-F rule would add
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    clear = {}
    for label in ("05.jpg", "06.jpg", "09.jpg"):
        page = corpus.page_by_label(label)
        rr = [ch for ch in page["runes"] if ch in IDX]
        if not rr:
            continue
        clear[label] = {"n": len(rr), "F": sum(1 for ch in rr if ch == STD[0]),
                        "rate": round(sum(1 for ch in rr if ch == STD[0]) / len(rr), 4)}
    out["clear_pages"] = clear
    print("clear pages (plaintext F rate):", json.dumps(clear, ensure_ascii=False), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_368_f_rate.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

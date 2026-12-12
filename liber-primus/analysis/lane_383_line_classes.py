"""Where does the line-initial bias come from: the transcription's wrapping, or the book's own text?

Lane 382 found the rune after a line break non-uniform at chi 79.0 against a relocated-break null of 27.5 +- 6.9, so the
effect is real and not the spacing of the wrap.  Two sources remain, and they are separable: the transcription breaks
lines at a fixed character width, so a break can fall after a page marker, after a word separator, or inside a word, and
each of those contexts has its own rune distribution; or the book itself puts something special at line starts.  This
classifies every line break by what precedes it and measures the line-initial monogram inside each class, which says
whether the bias is one context or all of them.
"""
import json
import os
import sys
from collections import Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

N = 29
IDX = m277.IDX
NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
BODY_FILES = ("relikd_p0-2.txt", "relikd_p3-7.txt", "relikd_p8-14.txt", "relikd_p15-22.txt", "relikd_p23-26.txt",
              "relikd_p27-32.txt", "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt")


def load():
    return "".join(open(os.path.join(m264.LP, "data", "sources", name), encoding="utf-8").read()
                   for name in BODY_FILES)


def main():
    text = load()
    lines = text.split("\n")
    out = {"lines": len(lines)}
    # line widths, to see the wrap
    widths = Counter(len(ln) for ln in lines)
    out["width_histogram_top"] = widths.most_common(6)
    print("line width histogram (top):", out["width_histogram_top"], flush=True)
    out["lines_ending_with_separator"] = sum(1 for ln in lines if ln and ln[-1] in "•⁘⁜")
    out["lines_ending_with_page_marker"] = sum(1 for ln in lines if ln and ln[-1] == "⁜")
    out["lines_ending_midword"] = sum(1 for ln in lines if ln and ln[-1] in IDX)
    print("line endings: separator %d, page marker %d, mid-word rune %d"
          % (out["lines_ending_with_separator"], out["lines_ending_with_page_marker"],
             out["lines_ending_midword"]), flush=True)

    freq = np.bincount([IDX[ch] for ch in text if ch in IDX], minlength=N).astype(float)
    freq /= freq.sum()

    def chi_of(runes):
        if not runes:
            return None, 0
        c = np.bincount(runes, minlength=N).astype(float)
        exp = freq * c.sum()
        return float(((c - exp) ** 2 / np.maximum(exp, 1e-9)).sum()), int(c.sum())

    classes = {"after_separator": [], "after_midword": [], "after_page_marker": [], "page_first_line": []}
    prev_page_end = True
    for ln in lines:
        first = next((ch for ch in ln if ch in IDX), None)
        if first is None:
            continue
        prev_ch = None
        for ch in ln:
            if ch in IDX or ch in "•⁘⁜":
                prev_ch = ch
                break
        if prev_page_end:
            classes["page_first_line"].append(IDX[first])
        prev_page_end = ln.strip().endswith("⁜") or not ln.strip()
    # classify each break by the character that ends the previous non-empty line
    prev = None
    for ln in lines:
        if not ln.strip():
            continue
        first = next((ch for ch in ln if ch in IDX), None)
        if first is not None and prev is not None:
            if prev == "⁜":
                classes["after_page_marker"].append(IDX[first])
            elif prev in "•⁘":
                classes["after_separator"].append(IDX[first])
            else:
                classes["after_midword"].append(IDX[first])
        last = next((ch for ch in reversed(ln) if ch in IDX or ch in "•⁘⁜"), None)
        prev = last
    for name, vals in classes.items():
        c, n = chi_of(vals)
        out[name] = {"n": n, "chi": round(c, 1) if c is not None else None,
                     "top": [{"rune": NAMES[int(j)], "count": int(v)}
                             for j, v in sorted(enumerate(np.bincount(vals, minlength=N)), key=lambda t: -t[1])[:4]]
                     if vals else []}
        print(name, out[name]["n"], out[name]["chi"], out[name]["top"], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_383_line_classes.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

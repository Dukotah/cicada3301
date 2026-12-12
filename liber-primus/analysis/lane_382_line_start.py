"""Is the line-initial excess a keystream restart, or the transcription's own hard wrapping?

Lane 381 found every word-position pool flat (chi 13-32 on 28 df) but the line-initial pool at chi 78.3, which would be
p ~ 1e-6 and would mean the keystream restarts at line boundaries.  Before that is believed, the transcription has to be
ruled out: the relikd files are hard-wrapped at a fixed width and K-COR-12 records that a line break splits a word and
carries no marker, so the rune after a break is a mid-word rune chosen by the wrap width.  A wrap artefact would show in
the runes just before the break as well, and would vanish when the breaks are moved to other mid-word positions with the
same spacing; a keystream restart would show only after the break and would survive both.  This measures the profile of
chi across offsets -4..+4 from the break, the rune counts that carry the excess, and a null with the breaks relocated.
"""
import json
import os
import sys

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
OFFSETS = range(-4, 5)


def load():
    return "".join(open(os.path.join(m264.LP, "data", "sources", name), encoding="utf-8").read()
                   for name in BODY_FILES)


def rune_stream_only(text):
    """(rune index list, index of runes that begin a line, index of runes that follow a word separator)"""
    runes, line_starts, word_starts = [], [], []
    at_line_start = False
    at_word_start = False
    for ch in text:
        if ch in IDX:
            runes.append(IDX[ch])
            if at_line_start:
                line_starts.append(len(runes) - 1)
            if at_word_start:
                word_starts.append(len(runes) - 1)
            at_line_start = False
            at_word_start = False
        elif ch == "\n":
            at_line_start = True
        elif ch in "•⁘⁜":
            at_word_start = True
    return runes, line_starts, word_starts


def profile(runes, starts, freq):
    rows = []
    for off in OFFSETS:
        idx = [s + off for s in starts if 0 <= s + off < len(runes)]
        if not idx:
            continue
        c = np.bincount([runes[i] for i in idx], minlength=N).astype(float)
        exp = freq * c.sum()
        chi = float(((c - exp) ** 2 / np.maximum(exp, 1e-9)).sum())
        rows.append({"offset": off, "n": int(c.sum()), "chi": round(chi, 1)})
    return rows


def main():
    text = load()
    runes, line_starts, word_starts = rune_stream_only(text)
    freq = np.bincount(runes, minlength=N).astype(float)
    freq /= freq.sum()
    out = {"runes": len(runes), "line_starts": len(line_starts), "word_starts": len(word_starts)}

    out["line_profile"] = profile(runes, line_starts, freq)
    print("line profile:", [(r["offset"], r["n"], r["chi"]) for r in out["line_profile"]], flush=True)
    out["word_profile"] = profile(runes, word_starts, freq)
    print("word profile:", [(r["offset"], r["n"], r["chi"]) for r in out["word_profile"]], flush=True)

    # what carries the excess at the line start?
    c0 = np.bincount([runes[i] for i in line_starts], minlength=N).astype(float)
    exp = freq * c0.sum()
    dev = (c0 - exp) / np.sqrt(np.maximum(exp, 1e-9))
    order = np.argsort(-np.abs(dev))[:6]
    out["line_start_top"] = [{"rune": NAMES[int(j)], "count": int(c0[j]), "expected": round(float(exp[j]), 1),
                              "z": round(float(dev[j]), 2)} for j in order]
    print("top deviations at line start:", out["line_start_top"], flush=True)

    # null: move the breaks to other rune positions with the same spacing
    rng = np.random.default_rng(7)
    gaps = np.diff([0] + sorted(line_starts))
    nulls = []
    for _ in range(60):
        pos, cur = [], 0
        for g in gaps[1:]:
            cur += int(g + rng.integers(-2, 3))
            cur = min(max(cur, 0), len(runes) - 1)
            pos.append(cur)
        c = np.bincount([runes[i] for i in pos], minlength=N).astype(float)
        expn = freq * c.sum()
        nulls.append(float(((c - expn) ** 2 / np.maximum(expn, 1e-9)).sum()))
    out["relocated_null"] = {"mean": round(float(np.mean(nulls)), 1), "sd": round(float(np.std(nulls, ddof=1)), 1),
                             "max": round(float(np.max(nulls)), 1)}
    print("relocated-break null:", out["relocated_null"], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_382_line_start.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

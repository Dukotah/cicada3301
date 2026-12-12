"""Does the keystream restart at a unit boundary? A pooled column would keep the plaintext's monogram.

EXP-217 asked whether the keystream restarts on every page and the answer was no.  The same question at smaller units -
word, line - has not been asked, and it is cheap because a restart is visible without any key: if the keystream resets at
the start of every unit, then the rune in position j of a unit is p_j + k_j, so the pool of all positions j (across
thousands of units) has the plaintext's monogram shifted by a constant, which is strongly non-uniform, while a continuous
keystream makes every such pool flat.  So pool the body's runes by position within the word and within the line, and test
each pool's monogram against the body's own frequency, which is flat by construction.  Controls: the same test on a known
cleartext page, where the answer must come out non-flat, and on the body with the separators shuffled, where it must come
out flat.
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
STD = m277.STD
SEPS = "•⁘⁜"
BODY_FILES = ("relikd_p0-2.txt", "relikd_p3-7.txt", "relikd_p8-14.txt", "relikd_p15-22.txt", "relikd_p23-26.txt",
              "relikd_p27-32.txt", "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt")
COLUMNS = 6


def load_body():
    return "".join(open(os.path.join(m264.LP, "data", "sources", name), encoding="utf-8").read()
                   for name in BODY_FILES)


def units(text, break_chars):
    """split into units on the given separators, returning lists of rune indices per unit"""
    out, cur = [], []
    for ch in text:
        if ch in IDX:
            cur.append(IDX[ch])
        elif ch in break_chars:
            if cur:
                out.append(cur)
                cur = []
    if cur:
        out.append(cur)
    return out


def columns(us, k=COLUMNS):
    cols = [[] for _ in range(k)]
    for u in us:
        for j, v in enumerate(u[:k]):
            cols[j].append(v)
    return cols


def chi(col, freq):
    if not col:
        return None, 0
    n = len(col)
    c = np.zeros(N)
    for v in col:
        c[v] += 1
    exp = freq * n
    return float(((c - exp) ** 2 / np.maximum(exp, 1e-9)).sum()), n


def main():
    text = load_body()
    body_freq = np.zeros(N)
    for ch in text:
        if ch in IDX:
            body_freq[IDX[ch]] += 1
    body_freq /= body_freq.sum()

    out = {"body_runes": int(sum(1 for ch in text if ch in IDX)), "columns": COLUMNS}
    # words: '•' separates, '⁜' closes a page and also separates words
    words = units(text, "•⁘⁜")
    lines = units(text, "\n")
    out["words"] = len(words)
    out["lines"] = len(lines)
    for name, us in (("word", words), ("line", lines)):
        cols = columns(us)
        rows = []
        for j, col in enumerate(cols):
            c, n = chi(col, body_freq)
            if c is None:
                continue
            rows.append({"position": j, "n": n, "chi": round(c, 1), "df": N - 1})
        out[name] = rows
        print(name, [(r["position"], r["n"], r["chi"]) for r in rows], flush=True)

    # controls: a known cleartext page (must be non-flat) and the body with the unit breaks shuffled
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    clear = corpus.page_by_label("05.jpg")["runes"]
    cw = units(clear, "•⁘⁜")
    ccols = columns(cw)
    c0, n0 = chi(ccols[0], body_freq)
    out["control_cleartext_word_initial"] = {"n": n0, "chi": round(c0, 1)}
    print("control cleartext word-initial: n=%d chi=%.1f" % (n0, c0), flush=True)

    rng = np.random.default_rng(3301)
    runes = [IDX[ch] for ch in text if ch in IDX]
    shuffled = list(runes)
    rng.shuffle(shuffled)
    lens = [len(u) for u in words]
    i, fake, cur = 0, [], []
    for L in lens:
        if i + L > len(shuffled):
            break
        fake.append(shuffled[i:i + L])
        i += L
    fcols = columns(fake)
    f0, fn0 = chi(fcols[0], body_freq)
    out["control_shuffled_word_initial"] = {"n": fn0, "chi": round(f0, 1)}
    print("control shuffled word-initial: n=%d chi=%.1f" % (fn0, f0), flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_381_restart_columns.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

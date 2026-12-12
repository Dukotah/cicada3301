"""Lane 324: anatomy of the lag-1 repeat deficit.

K-STAT-21 pinned the corpus defect to one lag: 104 adjacent equal runes where a uniform stream gives
462.9, and lags 2-25 exactly at ratio 1.00.  Two very different mechanisms can produce that, and until
now they were not separated:

  * a mechanical redraw on the symbol stream (the repair model of K-COR-53/54) - it sees only the
    sequence of runes, so it must act on adjacencies *inside words* and *across word boundaries*
    alike;
  * a spelling / transcription rule of the kind runic writing itself uses, where a doubled letter is
    written once - such a rule lives inside words and says nothing about the junction between two
    words.

So the split is the test.  Also reported per rune: which runes carry the deficit, and whether the
deficit is the same for a rune that is common and one that is rare.  If the mechanism is a uniform
redraw, every rune loses repeats in proportion to its own frequency; if it is a rule about
particular glyphs, the loss is concentrated.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

IDX = m277.IDX
N = 29
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
PASS = set("-&$\u00a7")


def parse_words():
    """page -> list of words, where a word is a maximal run of runes"""
    raw = open(os.path.join(m264.LP, "data", "sources", "rtkd_master.txt"),
               encoding="utf-8").read()
    body = raw.split("Page     : %", 1)[1] if "Page     : %" in raw else raw
    pages, words, word = [], [], []
    for ch in body:
        if ch in IDX:
            word.append(ch)
        elif ch in PASS:
            continue
        else:
            if word:
                words.append("".join(word))
                word = []
            if ch == "%":
                pages.append(words)
                words = []
    if word:
        words.append("".join(word))
    if words:
        pages.append(words)
    return pages


def split_pages(pages):
    """(inside-word adjacencies, across-word adjacencies) per ciphertext page"""
    inside, across = [], []
    for n, words in enumerate(pages, start=1):
        if n in CLEARTEXT:
            continue
        idx = [[IDX[c] for c in w] for w in words if len(w) >= 1]
        if sum(len(w) for w in idx) < 40:
            continue
        flat, cuts = [], set()
        for w in idx:
            flat.extend(w)
            cuts.add(len(flat) - 1)          # last position of this word
        for i in range(len(flat) - 1):
            pair = (flat[i], flat[i + 1])
            if i in cuts:
                across.append(pair)
            else:
                inside.append(pair)
    return inside, across


def report(pairs, label):
    if not pairs:
        return {"n": 0}
    a = np.array(pairs, dtype=np.int32)
    n = len(a)
    cnt = np.bincount(a[:, 0], minlength=N).astype(np.float64)
    obs = int((a[:, 0] == a[:, 1]).sum())
    # monogram-conditional expectation: sum_j f_j (f_j - 1) / n
    exp_mono = float((cnt * (cnt - 1)).sum() / n)
    exp_unif = n / N
    sd = float(np.sqrt(max(exp_mono * (1 - 1.0 / N), 1e-9)))
    return {"n": n, "observed": obs,
            "expected_uniform": round(exp_unif, 2),
            "expected_monogram": round(exp_mono, 2),
            "ratio_monogram": round(obs / exp_mono, 4) if exp_mono else None,
            "z_monogram": round((obs - exp_mono) / sd, 3),
            "monogram": [int(v) for v in cnt]}


def per_rune(pairs):
    a = np.array(pairs, dtype=np.int32)
    cnt = np.bincount(a[:, 0], minlength=N).astype(np.float64)
    dbl = np.bincount(a[a[:, 0] == a[:, 1], 0], minlength=N)
    exp = cnt * (cnt - 1) / len(a)
    rows = []
    for j in range(N):
        e = exp[j]
        sd = np.sqrt(max(e * (1 - 1.0 / N), 1e-9))
        rows.append({"rune": int(j), "count": int(cnt[j]), "doubles": int(dbl[j]),
                     "expected": round(float(e), 3),
                     "z": round(float((dbl[j] - e) / sd), 2) if e > 0 else None})
    return rows


def main():
    pages = parse_words()
    inside, across = split_pages(pages)
    out = {"pages": len(pages),
           "inside": report(inside, "inside"),
           "across": report(across, "across")}
    both = inside + across
    out["total"] = report(both, "total")
    out["per_rune_inside"] = per_rune(inside)
    out["per_rune_across"] = per_rune(across)
    print(json.dumps({k: out[k] for k in ("pages", "inside", "across", "total")},
                     ensure_ascii=False), flush=True)
    silent = [r["rune"] for r in out["per_rune_inside"] if r["expected"] >= 5 and r["doubles"] == 0]
    print("runes with >=5 expected doubles inside words and zero observed:", silent, flush=True)
    print("worst z inside:", sorted(out["per_rune_inside"], key=lambda r: r["z"] or 0)[:6], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_324_repeat_anatomy.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()

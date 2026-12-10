"""C-02 (upstream handoff, never run): a forcing detector that the pooled monogram test is blind to.

The pooled monogram chi-square of LP2 is 26.4 on 28 df -- indistinguishable from uniform -- and the
upstream note is right that this is *not* the same as "no constraint was imposed". A constraint that the
author had to satisfy at particular positions (an acrostic, a layout rule, a first-rune-of-line message)
is invisible to the pooled marginal by construction and visible only class by class.

So: for each position class, compare the class's symbol distribution with the body it was drawn from, take
the largest single-symbol excess as a z, and calibrate the maximum over classes and symbols against a
surrogate that destroys exactly the association being tested -- identities permuted within each page, so
line lengths, word lengths, page lengths and the global multiset are all preserved.

Two statistics per class: the max-symbol z (a forcing leaves a strong single symbol) and Kuiper's V (a
forcing may spread over several symbols).  The bar is the surrogate's maximum over the same search, not a
normal quantile, because the search is over 29 symbols and six classes.

Usage: py -3 lane_c02_forcing.py [nsurr]
"""
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RUNE_LO, RUNE_HI = 0x16A0, 0x16F1
MOD = 29


def parse(path):
    """Pages -> lines -> words -> rune indices, with the file's own separators as the structure.

    '-' separates words, '.' ends a sentence inside a line, '/' ends a line, '%' ends a page.  That is the
    transcription's own convention (604 line ends, 55 page ends), so the classes below are the printed
    ones and not an imposition.
    """
    pages, lines, line, word, cur = [], [], [], [], None
    for ch in open(path, encoding="utf-8", errors="replace").read():
        o = ord(ch)
        if RUNE_LO <= o < RUNE_HI:
            if cur is None:
                cur = 0
            cur = cur * 31 + (o - RUNE_LO)               # stable per-word identity, not needed below
            word.append(o)
        else:
            if word:
                line.append(list(word))
                word = []
            if ch == "/":
                if line:
                    lines.append(line)
                line = []
            elif ch == "%":
                if line:
                    lines.append(line)
                line = []
                if lines:
                    pages.append(lines)
                lines = []
    if line:
        lines.append(line)
    if lines:
        pages.append(lines)
    # map codepoints to indices by sorted order (relabelling is invariant for every statistic here)
    flat = sorted({c for pg in pages for ln in pg for w in ln for c in w})
    m = {c: i for i, c in enumerate(flat)}
    idx_tbl = {i: chr(c) for c, i in m.items()}
    out = [[[[m[c] for c in w] for w in ln] for ln in pg] for pg in pages]
    return out, idx_tbl


def classes(pages):
    """Position classes over the whole book, each as a list of rune indices."""
    out = {k: [] for k in ("line first", "line second", "line last",
                           "word first", "word last", "page first", "page last")}
    for pg in pages:
        if pg:
            out["page first"].append(pg[0][0][0])
            out["page last"].append(pg[-1][-1][-1])
        for ln in pg:
            if not ln:
                continue
            runes = [c for w in ln for c in w]
            if len(runes) >= 2:
                out["line first"].append(runes[0])
                out["line second"].append(runes[1])
                out["line last"].append(runes[-1])
            for w in ln:
                if w:
                    out["word first"].append(w[0])
                    out["word last"].append(w[-1])
    return out


def max_z(sample, body):
    """Largest single-symbol excess of `sample` over the frequencies of `body`, as an exact-ish z."""
    n = len(sample)
    cs = [0] * MOD
    for x in sample:
        cs[x] += 1
    tot = len(body)
    cb = [0] * MOD
    for x in body:
        cb[x] += 1
    best = (0.0, None)
    for s in range(MOD):
        p = (cb[s] + 0.5) / (tot + 0.5 * MOD)
        e = n * p
        sd = math.sqrt(max(n * p * (1 - p), 1e-12))
        z = (cs[s] - e) / sd
        if abs(z) > abs(best[0]):
            best = (z, s)
    return best


def kuiper(sample, body):
    n, m = len(sample), len(body)
    cs = [0] * MOD
    for x in sample:
        cs[x] += 1
    cb = [0] * MOD
    for x in body:
        cb[x] += 1
    fs = fm = d1 = d2 = 0.0
    for s in range(MOD):
        fs += cs[s] / n
        fm += cb[s] / m
        d1 = max(d1, fs - fm)
        d2 = max(d2, fm - fs)
    return d1 + d2


def measure(pages, cls):
    body_sample = []
    for pg in pages:
        for ln in pg:
            for w in ln:
                body_sample.extend(w)
    res = {}
    for name, sample in cls.items():
        if len(sample) < 50:
            res[name] = None
            continue
        z, s = max_z(sample, body_sample)
        res[name] = (z, s, kuiper(sample, body_sample), len(sample))
    return res


def surrogate(pages, rng):
    """Identities permuted inside each page: margins, line lengths, word lengths, page lengths kept."""
    out = []
    for pg in pages:
        flat = [c for ln in pg for w in ln for c in w]
        rng.shuffle(flat)
        new, k = [], 0
        for ln in pg:
            nl = []
            for w in ln:
                nl.append(flat[k:k + len(w)])
                k += len(w)
            new.append(nl)
        out.append(new)
    return out


def main():
    nsurr = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    path = os.path.join(HERE, "..", "data", "krisyotam_runes.txt")
    pages, tbl = parse(path)
    pages = pages[:-2]                      # the file's last two blocks are the solved pages
    n = sum(len(w) for pg in pages for ln in pg for w in ln)
    print(f"{len(pages)} pages, {sum(len(pg) for pg in pages)} lines, {n} runes")

    cls = classes(pages)
    real = measure(pages, cls)
    rng = random.Random(3301)
    sur = {k: [] for k in cls}
    for _ in range(nsurr):
        sp = surrogate(pages, rng)
        s = measure(sp, classes(sp))
        for k, v in s.items():
            if v:
                sur[k].append(abs(v[0]))
    print(f"\n  {'class':12s} {'n':>5s} {'max z':>7s} {'sym':>4s} {'surr max |z| mean':>18s}"
          f" {'95th':>6s} {'Kuiper':>7s}")
    for name in cls:
        v = real[name]
        if not v:
            continue
        m = statistics.fmean(sur[name]) if sur[name] else float("nan")
        q = sorted(sur[name])[int(0.95 * len(sur[name]))] if sur[name] else float("nan")
        flag = "  <- outside the surrogate's 95th" if abs(v[0]) > q else ""
        print(f"  {name:12s} {v[3]:5d} {v[0]:+7.2f} {v[1]:4d} {m:18.2f} {q:6.2f} {v[2]:7.4f}{flag}")
    best = max(((abs(v[0]), k, v) for k, v in real.items() if v), key=lambda t: t[0])
    print(f"\n  largest |z| over all classes and symbols: {best[0]:.2f} ({best[1]}, symbol {best[2][1]})")
    print(f"  Bonferroni bar at 0.05 over {len(cls)} classes x 29 symbols = {29*len(cls)} tests: "
          f"|z| > 3.9")
    print("  A forcing leaves either one dominant symbol (max z) or a spread (Kuiper); both are compared")
    print("  against the surrogate that kept the page's own multiset and structure.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

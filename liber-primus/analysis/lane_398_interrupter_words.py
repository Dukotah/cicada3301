"""Lane 398: do the recovered interrupters stand at word starts, and is that usable as a resynchronisation rule?

K-COR-74 left the interrupters' purpose open with a weak hint: the four it could place on 03.jpg's opening tended to begin
a word.  Lane 388 then recovered all seven of 03.jpg's positions and four of 04.jpg's by search, which makes the question
answerable on thirteen positions instead of seven.  It matters beyond curiosity: the drift each interrupter causes is what
costs a screen the tail of a page (K-INST-33), and if interrupters sit at word starts then the drift is computable from the
transcription's own word delimiting, with no key and no search - a deterministic resynchronisation for every block.

This lane locates each solved page in the master text, marks the master's own word starts, and tests the recovered positions
against them, with the page's other runes and a label-shuffled control as the comparison.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX


def parse_with_words():
    """the master text as pages of runes, plus the position of every word start in each page"""
    raw = open(os.path.join(os.path.dirname(HERE), "data", "sources", "rtkd_master.txt"), encoding="utf-8").read()
    body = raw.split("Page     : %", 1)[1] if "Page     : %" in raw else raw
    pages, per_page = [], []
    page, starts, atstart = [], [], False
    for ch in body:
        if ch in IDX:
            if not atstart:
                starts.append(len(page))
                atstart = True
            page.append(ch)
        elif ch == "%":
            pages.append("".join(page))
            per_page.append(starts)
            page, starts, atstart = [], [], False
        else:
            atstart = False
    if page:
        pages.append("".join(page))
        per_page.append(starts)
    return pages, per_page


def main():
    pages, word_starts = parse_with_words()
    out = {"pages": {}}
    rows = []
    # 03.jpg = block 2 plus block 3's first 143 runes; 04.jpg = block 3's last 121; 14.jpg located by search
    ct2 = [IDX[c] for c in pages[1]]
    ct3 = [IDX[c] for c in pages[2]]
    known = {"03.jpg": (ct2 + ct3[:143], word_starts[1] + [len(ct2) + s for s in word_starts[2] if s < 143],
                        [48, 74, 84, 132, 159, 160, 250]),
             "04.jpg": (ct3[143:], [s - 143 for s in word_starts[2] if s >= 143], [27, 49, 71, 120])}
    # 14.jpg: find it in the joined master text by matching the corpus transcription
    joined = np.array([IDX[c] for c in "".join(pages) if c in IDX], dtype=np.int64)
    c14 = np.array([IDX[c] for c in "".join(ch for ch in corpus.page_by_label("14.jpg")["runes"] if ch in IDX)],
                   dtype=np.int64)
    best = (0, None)
    for off in range(0, len(joined) - len(c14)):
        m = min(len(c14), len(joined) - off)
        if m <= 0:
            continue
        a = float((joined[off:off + m] == c14[:m]).mean())
        if a > best[0]:
            best = (a, off)
    print("14.jpg located at offset %s with agreement %.3f" % (best[1], best[0]), flush=True)
    flat_starts = sorted(s + o for p, st in enumerate(word_starts) for s in st
                         for o in [sum(len(pages[q]) for q in range(p))])
    if best[1] is not None:
        known["14.jpg"] = (list(joined[best[1]:best[1] + len(c14)]),
                           [s - best[1] for s in flat_starts if best[1] <= s < best[1] + len(c14)],
                           [49, 58])

    allpos, allstart = [], []
    for label, (runes, starts, skips) in known.items():
        st = set(starts)
        hits = sum(1 for s in skips if s in st)
        base = sum(1 for i in range(len(runes)) if i in st) / max(1, len(runes))
        # control: random positions of the same count
        rng = np.random.default_rng(7)
        null = [sum(1 for p in rng.choice(len(runes), size=len(skips), replace=False) if p in st)
                for _ in range(4000)]
        print("%-7s %3d runes, %d word starts (%.3f), %d interrupters, %d at a word start; null mean %.2f, p %.4f"
              % (label, len(runes), len(st), base, len(skips), hits, float(np.mean(null)),
                 float((np.array(null) >= hits).mean())), flush=True)
        out["pages"][label] = {"runes": len(runes), "word_starts": len(st), "interrupters": skips, "hits": hits,
                               "base_rate": round(base, 3), "null_mean": round(float(np.mean(null)), 2),
                               "p": round(float((np.array(null) >= hits).mean()), 4)}
        allpos += [(label, s, s in st) for s in skips]
        allstart += [s in st for s in skips]
    print("pooled: %d of %d interrupters at a word start" % (sum(allstart), len(allstart)), flush=True)
    out["pooled"] = {"hits": int(sum(allstart)), "of": len(allstart)}
    json.dump(out, open(os.path.join(HERE, "lane_398_interrupter_words.json"), "w"), indent=1)


if __name__ == "__main__":
    main()

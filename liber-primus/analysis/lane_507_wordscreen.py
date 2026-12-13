"""Lane 507: do any of the map's stored candidates contain a piece of the book?

The map's candidates are all judged by a language score, which is the right instrument for prose but says nothing about
the specific failure that matters most here: a decode that is *nearly* right.  If a candidate at some length has found
part of a passage - even with the wrong key, the wrong offset or the wrong interrupter rule - it can carry a run of runes
from the book's own cleartext, and a quadgram score would bury that under the rest of a wrong page.

So this lane takes every candidate the map stores (lengths nine, twelve and sixteen over all blocks), decodes each block
with it under the F-aware model, and asks the plainest question there is: does the decode share a run of eight or more
runes with any part of the book's decoded text?  The control is the same question asked of a shuffle of each block.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
from lane_365_decoder_on_real import NAMES  # noqa: E402
import pscreen  # noqa: E402
from lane_503_em_climb import decode_align, decoded  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_507_wordscreen.json")
IDX = l384.IDX
NAME_TO_IDX = {name: i for i, name in enumerate(NAMES)}
MIN_RUN = 8


def shingles(seq, k):
    return {bytes(seq[i:i + k].tolist()) for i in range(len(seq) - k + 1)}


def book_text():
    """the book's own decoded runes, concatenated per block, as index arrays"""
    pages = l384.m277.parse_master()
    out = {}
    for block in sorted(l384.CLEARTEXT):
        out[block] = np.asarray([IDX[c] for c in pages[block - 1] if c in IDX], dtype=np.int64)
    return out


def parse_key(s):
    names, i = [], 0
    order = sorted(range(N), key=lambda j: -len(NAMES[j]))
    while i < len(s):
        for j in order:
            nm = NAMES[j]
            if s.startswith(nm, i):
                names.append(nm)
                i += len(nm)
                break
        else:
            return None
    return names


def best_run(seq, book_sets, kmax=12):
    """longest run of the decode that appears anywhere in the book"""
    for k in range(kmax, MIN_RUN - 1, -1):
        for i in range(len(seq) - k + 1):
            chunk = bytes(seq[i:i + k].tolist())
            for b, s in book_sets.items():
                if chunk in s:
                    return k
    return 0


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    book = book_text()
    book_sets = {b: shingles(seq, MIN_RUN) for b, seq in book.items()}
    sources = [("analysis/lane_499_gaps_corpus.json", 9, "rows"),
               ("analysis/lane_503_corpus.json", 12, "rows"),
               ("analysis/lane_489_sixteen_corpus.json", 16, "rows")]
    for path, L, key in sources:
        full = os.path.join(os.path.dirname(HERE), path) if path.startswith("analysis/") else path
        d = json.load(open(full))
        for tag, rec in sorted(d.get(key, {}).items()):
            if rec.get("length", L) != L:
                continue
            name = "%s_%s" % (os.path.basename(path)[:12], tag)
            if name in rows:
                continue
            names = parse_key(rec["key"])
            if names is None or len(names) != L:
                continue
            ct = np.asarray([IDX[c] for c in pages[rec["page"] - 1] if c in IDX], dtype=np.int64)
            key = np.asarray([NAME_TO_IDX[n] for n in names], dtype=np.int64)
            _, phi, kind = decode_align(ct, key, QLOG)
            dec = decoded(ct, key, phi, kind)
            real = best_run(dec, book_sets)
            rng = np.random.default_rng(507)
            null = 0
            for _ in range(3):
                sh = ct.copy()
                rng.shuffle(sh)
                _, p2, k2 = decode_align(sh, key, QLOG)
                null = max(null, best_run(decoded(sh, key, p2, k2), book_sets))
            rows[name] = dict(page=int(rec["page"]), length=L, run=real, null_run=null)
            print("%-18s L%-2d page %2d  longest book run %2d  (shuffle %d)" % (name, L, rec["page"], real, null),
                  flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    if rows:
        best = max(rows.items(), key=lambda kv: kv[1]["run"])
        print("\nbest over %d candidates: %s with a run of %d (shuffle %d)"
              % (len(rows), best[0], best[1]["run"], best[1]["null_run"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Lane 509: do the corpus and the solved pages have the same doublet structure?

Lane 508 read the alignment off the two solved pages with their printed keys and found almost no dropped key runes: 1 in
394 positions on 03.jpg, 0 in 319 on 14.jpg, where a shuffle of the same block under the same key needs 34 to 47.  That
is not a small difference - the map's whole instrument carries a drop prior of 3.4 per cent because the *corpus* needs
one, and the pages whose mechanism is known do not.

Which raises a question the map has never asked in this form: where does the corpus's missing-doublet statistic come
from?  K-STAT-23 established that the unsolved blocks hold 86 doubled runes where 445 are expected, and K-INST-88 read
that as about 3.4 per cent of runes being deleted.  If the solved pages show the same deficiency, it is a property of the
book's typography or of the whole encipherment, and nothing follows about the corpus specifically.  If they do not, then
the corpus was produced by a different process than the pages that are solved, and every negative in this map is a
statement about that process rather than about the book.

So: count adjacent equal runes in the ciphertext of everything - the two solved pages, the twelve cleartext blocks, and
all fifty-six unsolved blocks - and compare each to 1/29 of its length, which is what a uniform stream gives.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_509_doublets.json")
IDX = l384.IDX


def doubles(seq):
    a = np.asarray(seq, dtype=np.int64)
    if len(a) < 2:
        return 0, 0
    hits = int((a[1:] == a[:-1]).sum())
    return hits, len(a) - 1


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    pages = l384.m277.parse_master()
    rows = out.setdefault("rows", {})
    solved_unique = {2, 3, 13, 14}
    for page in range(1, len(pages) + 1):
        tag = str(page)
        if tag in rows:
            continue
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        if len(ct) < 40:
            continue
        hits, pairs = doubles(ct)
        if page in solved_unique:
            kind = "solved" if page in (3, 14) else "cleartext"
        elif page in l384.CLEARTEXT:
            kind = "cleartext"
        else:
            kind = "unsolved" if page in l417.unsolved() else "other"
        rows[tag] = dict(page=int(page), kind=kind, len=int(len(ct)), doubles=hits, pairs=int(pairs),
                         rate=round(hits / max(1, pairs), 5), expected=round(1.0 / N, 5))
        print("page %2d %-9s len=%4d doubles=%3d of %4d  rate %.4f  (uniform %.4f)"
              % (page, kind, len(ct), hits, pairs, rows[tag]["rate"], 1.0 / N), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    for kind in ("solved", "cleartext", "unsolved"):
        sel = [r for r in rows.values() if r["kind"] == kind]
        if not sel:
            continue
        hits = sum(r["doubles"] for r in sel)
        pairs = sum(r["pairs"] for r in sel)
        exp = pairs / N
        sd = (exp * (1 - 1.0 / N)) ** 0.5
        out.setdefault("summary", {})[kind] = dict(blocks=len(sel), doubles=int(hits), pairs=int(pairs),
                                                  rate=round(hits / max(1, pairs), 5),
                                                  expected=round(exp, 1),
                                                  z=round((hits - exp) / max(1e-9, sd), 2))
        print("%-9s blocks %2d  doubles %4d of %5d  rate %.4f  expected %.1f  z %+.2f"
              % (kind, len(sel), hits, pairs, hits / max(1, pairs), exp, (hits - exp) / max(1e-9, sd)), flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print(json.dumps(out.get("summary"), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

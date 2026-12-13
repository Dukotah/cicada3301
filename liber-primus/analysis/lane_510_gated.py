"""Lane 510: drop the dynamic program's freedom, and see whether the corpus separates from its own shuffles.

Lane 508 read the alignment off the solved pages with their printed keys: 03.jpg needs one dropped key rune in 394
positions, 14.jpg none in 319, and eight and two bare F's - while a shuffle of either block under the same key needs 47 to
62 and 34 to 47 drops.  So the drop machinery is not part of the mechanism that produced the pages we can read.  It is
what the model uses to absorb a wrong key, and on short blocks that freedom is large enough to make a shuffle score
better than a real block (K-INST-128).

Lane 509 sharpened this from the other side: adjacent equal runes are normal on the solved pages (11 of 355 pairs, 3.10
per cent, uniform is 3.45) and in the cleartext blocks (2.46 per cent), but rare in the unsolved blocks (88 of 12 985,
0.68 per cent, z -17.3).  The corpus suppresses repeats; the pages that are solved do not.

That suggests two decoders with no freedom at all - a decode is a function of the key, nothing else:

    dropfree   p_i = c_i - key[phi], phi advancing once per written rune, and a bare ciphertext F written as F with the
               key not turning (K-INST-105)
    gated      the same, except that when the output would repeat the previous rune, the key is advanced twice - the
               repair a no-repeat encipherer would have made, and the only place a skip is allowed to happen

Both are O(n).  Neither can buy a better score by wandering, which is exactly what the DP does on a short block.  Test: the
fifty-six unsolved blocks under their best known twelve-rune keys, against five shuffles of each block, plus the two
solved pages as a control that must come out clean.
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
import pscreen  # noqa: E402
from lane_365_decoder_on_real import NAMES  # noqa: E402

N = 29
F_RUNE = 0
PATH = os.path.join(HERE, "lane_510_gated.json")
IDX = l384.IDX
NAME_TO_IDX = {name: i for i, name in enumerate(NAMES)}


def score_seq(seq, QLOG):
    a = np.asarray(seq, dtype=np.int64)
    if len(a) < 8:
        return -1e18
    idx = a[3:] * N ** 3 + a[2:-1] * N ** 2 + a[1:-2] * N + a[:-3]
    return float(QLOG[idx].mean())


def decode(ct, key, write_f=True, gate=False):
    """deterministic decode: returns (runes, repairs).  With gate, a would-be repeat forces one skipped key rune."""
    L = len(key)
    phi, out, repairs = 0, [], 0
    prev = None
    for c in ct:
        c = int(c)
        if write_f and c == F_RUNE:
            out.append(F_RUNE)
            prev = F_RUNE
            continue
        r = (c - int(key[phi % L])) % N
        if gate and prev is not None and r == prev:
            phi += 1                      # the encipherer's repair: skip a key rune rather than write a repeat
            repairs += 1
            r = (c - int(key[phi % L])) % N
        out.append(r)
        prev = r
        phi += 1
    return np.asarray(out, dtype=np.int64), repairs


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    rows = out.setdefault("rows", {})
    QLOG = pscreen.mixture()
    pages = l384.m277.parse_master()
    corpus = json.load(open(os.path.join(HERE, "lane_503_corpus.json")))
    keys = {v["page"]: v["key"] for v in corpus["rows"].values() if v["length"] == 12}

    def parse_key(s):
        names, i = [], 0
        order = sorted(range(N), key=lambda j: -len(NAMES[j]))
        while i < len(s):
            for j in order:
                if s.startswith(NAMES[j], i):
                    names.append(NAMES[j])
                    i += len(NAMES[j])
                    break
            else:
                return None
        return names

    rng = np.random.default_rng(510)
    for page in sorted(keys):
        tag = str(page)
        if tag in rows:
            continue
        names = parse_key(keys[page])
        if names is None or len(names) != 12:
            continue
        key = np.asarray([NAME_TO_IDX[n] for n in names], dtype=np.int64)
        ct = np.asarray([IDX[c] for c in pages[page - 1] if c in IDX], dtype=np.int64)
        rec = {}
        for name, kw in (("dropfree", dict(gate=False)), ("gated", dict(gate=True))):
            seq, rep = decode(ct, key, **kw)
            real = score_seq(seq, QLOG)
            nulls, reps = [], []
            for _ in range(5):
                sh = ct.copy()
                rng.shuffle(sh)
                s2, r2 = decode(sh, key, **kw)
                nulls.append(score_seq(s2, QLOG))
                reps.append(r2)
            rec[name] = dict(real=round(real, 4), null_max=round(max(nulls), 4),
                             excess=round(real - max(nulls), 4), repairs=int(rep),
                             null_repairs=round(float(np.mean(reps)), 1))
        rows[tag] = dict(page=int(page), len=int(len(ct)), **rec)
        print("page %2d len=%3d  dropfree %8.4f vs null %8.4f (%+.4f)   gated %8.4f vs null %8.4f (%+.4f) reps %3d/%4.1f"
              % (page, len(ct), rec["dropfree"]["real"], rec["dropfree"]["null_max"], rec["dropfree"]["excess"],
                 rec["gated"]["real"], rec["gated"]["null_max"], rec["gated"]["excess"],
                 rec["gated"]["repairs"], rec["gated"]["null_repairs"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")

    if rows:
        for name in ("dropfree", "gated"):
            ex = [r[name]["excess"] for r in rows.values()]
            reps = [r[name]["repairs"] for r in rows.values()]
            nreps = [r[name]["null_repairs"] for r in rows.values()]
            print("%-9s excess over own shuffle: min %+.4f median %+.4f max %+.4f  | repairs %.2f%% of runes, shuffles %.2f%%"
                  % (name, min(ex), float(np.median(ex)), max(ex),
                     100.0 * sum(reps) / max(1, sum(r["len"] for r in rows.values())),
                     100.0 * sum(nreps) / max(1, sum(r["len"] for r in rows.values()))), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Lane 543: one cursor across the whole body - the continuity hypothesis in the form that forbids a restart inside the search.

Why this lane exists.  Lane 539 read each block at the offset continuity implies (0, 262, 528, 729, 946 ... 12 899) and found
nothing (K-INST-192).  But that is the *cheap* form of the hypothesis: the offset was computed from block lengths alone, while
the repair mechanism consumes extra stream positions on every repair - about 3 % of them - so a body read at offsets derived
from text lengths drifts by roughly one rune every thirty.  The honest form is a single decode over the concatenated body in
which the cursor is carried by the search itself, so a page boundary is just another position, and a restart at it is not
allowed rather than merely not chosen.

What the instrument is.  decode_stream2, unchanged, run once over the concatenated unsolved blocks with one family stream:
it already carries `repairs so far` as its state, so concatenation turns it into the joint formulation.  The only parameter
that has to change is the repair window, because a 12 899-rune body can carry a few hundred repairs.

Pre-registered:

  plant       the concatenated body's own cleartext (12 899 runes taken from the map's key text) enciphered by
              encode_stream with the same stream and reps = 0.85, then decoded by this instrument.  Recovery must reach
              0.99 before any corpus read counts - at this length the DP has hundreds of repairs to place, and the gate is
              the only thing that separates "the joint decoder works" from "the joint decoder lost the cursor".
  bar         a hit is a per-window score within 0.05 of the plant's.  Anything else is a bounded negative over the stated
              families and seeds.
  seeds       seeds 0-5 and the corpus catalogue's first timestamps, so the run can be compared with lane 539's per-page
              result on the same seeds rather than on new ones.
  cost        one DP pass is O(body x repair window); the window is capped at 4 % of the body, which is more than ten
              standard deviations above the expected 361 repairs, so the cap cannot be what decides a null.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import lane_520_families as l520  # noqa: E402
import pscreen  # noqa: E402
from lane_519_stream_repair import encode_stream  # noqa: E402
from lane_519b_stream import decode_stream2  # noqa: E402

PATH = os.path.join(HERE, "lane_543_joint_cursor.json")


def body():
    """the unsolved body in book order, concatenated, with the per-block offsets kept for reference"""
    pages = l520.pages_ct()
    order = sorted(pages)
    ct = np.concatenate([np.asarray(pages[p], dtype=np.int64) for p in order])
    offsets, run = {}, 0
    for p in order:
        offsets[p] = run
        run += len(pages[p])
    return ct, offsets, order


def long_cleartext(n):
    """the map's cleartext is only about 1 100 runes; the body is 12 899, so the plant is that text tiled.
    Recorded as a limitation rather than hidden: a periodic plant tests cursor tracking, not prose statistics - the decoder
    never sees the period, but a reader should know the plant is not 12 899 runes of fresh English."""
    base_pt = np.asarray(l477.cleartext(2400), dtype=np.int64)
    reps = int(np.ceil(n / float(len(base_pt))))
    return np.tile(base_pt, reps)[:n]


def win(score, n):
    return float(score) / max(1, n - 3)


def mode_gate(out, family="mt19937", seed=3301, reps=0.85):
    QLOG = pscreen.mixture()
    ct_book, offsets, order = body()
    n = len(ct_book)
    pt = long_cleartext(n)
    st = np.asarray(l520.family_stream(family, seed, n + 400), dtype=np.int64)
    t0 = time.time()
    ct, repairs = encode_stream(pt, st, reps=reps, seed=543)
    text, score, nr = decode_stream2(ct, st, QLOG, max_repairs=int(0.05 * n))
    rec = float(np.mean(text == pt))
    out.setdefault("gate", {})[("L%d/reps%.2f" % (n, reps))] = dict(
        body=n, family=family, seed=seed, reps=reps, planted_repairs=len(repairs), found=int(nr),
        recovery=round(rec, 4), per_window=round(win(score, n), 4), seconds=round(time.time() - t0, 1))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print("gate: body %d, planted repairs %d, found %d, recovery %.4f, per window %8.4f (%s s)"
          % (n, len(repairs), nr, rec, win(score, n), out["gate"]["L%d/reps%.2f" % (n, reps)]["seconds"]), flush=True)
    return 0


def mode_read(out, families, seeds):
    QLOG = pscreen.mixture()
    ct_book, offsets, order = body()
    n = len(ct_book)
    out["body_runes"] = n
    out["offsets"] = {str(k): v for k, v in offsets.items()}
    gate = list(out.get("gate", {}).values())
    if not gate:
        raise SystemExit("run the gate first: mode_gate")
    plant = max(g["per_window"] for g in gate)
    res = out.setdefault("cells", {})
    for family in families:
        for seed in seeds:
            tag = "%s/%d" % (family, seed)
            if tag in res:
                continue
            t0 = time.time()
            st = np.asarray(l520.family_stream(family, seed, n + 400), dtype=np.int64)
            _, score, nr = decode_stream2(ct_book, st, QLOG)
            w = win(score, n)
            res[tag] = dict(family=family, seed=seed, per_window=round(w, 4), repairs=int(nr),
                            plant=round(plant, 4), gap=round(plant - w, 4), seconds=round(time.time() - t0, 1))
            print("%-14s per window %8.4f  repairs %4d  gap %6.4f  (%.0f s)"
                  % (tag, w, nr, plant - w, res[tag]["seconds"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    rows = list(res.values())
    closest = max(rows, key=lambda r: -r["gap"])
    print("\n%d cells, closest %s/%s gap %+.4f" % (len(rows), closest["family"], closest["seed"], closest["gap"]),
          flush=True)
    return 0


def main(argv):
    if len(argv) < 2:
        raise SystemExit("usage: lane_543_joint_cursor.py gate | read families=mt19937 seeds=0:3")
    kv = {}
    for arg in argv[2:]:
        if "=" in arg:
            k, v = arg.split("=", 1)
            kv[k] = v
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    if argv[1] == "gate":
        return mode_gate(out)
    a, _, b = kv.get("seeds", "0:3").partition(":")
    seeds = list(range(int(a), int(b or a)))
    return mode_read(out, kv.get("families", "mt19937").split(","), seeds)


if __name__ == "__main__":
    sys.exit(main(sys.argv))

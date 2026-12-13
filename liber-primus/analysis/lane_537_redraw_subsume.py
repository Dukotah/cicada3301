"""Lane 537: is the redraw reading of the suppression a hole in the search, or is it already inside it?

Why this lane exists.  The settled part of the map describes the suppression as a *redraw* (K-COR-20, K-STR-09): when the
rune about to be written would repeat, the rune is redrawn rather than the key advanced.  Every search in this tree is
built on the *advance* reading instead, and the audit plan has carried the difference as an I1 gap - "the two decoders
differ on the ~2.8 % of positions that are erasures under one and recoverable under the other, so a positive would not
survive the wrong decoder".

That sentence is testable, and the two readings differ in one structural way that decides it:

    advance    the key index at position i is i + (repairs before i); the plaintext is unchanged; decoders need a
               Viterbi over (position x repairs) and a repaired position is recoverable.
    redraw     the key index at position i is exactly i - nothing advances - and the rune that is written is a
               *different* rune from the one the author wrote.  Decryption is then plain subtraction with no hidden
               state, and about four fifths of the would-be repeats are lost to the redraw.

If the second reading is true, its decode is the zero-repair path - and the advance decoder searches that path rather
than excluding it.  So the question is not "which decoder" but "does this tree's instrument recover a redraw corpus",
which is a plant measurement, not an argument.

Pre-registered before the numbers are seen:

  plant       English text at 240 and 400 runes, enciphered by redraw_encode at redraw probabilities 0.8, 0.5 and 0.0 on
              six streams, then decoded by decode_stream2 - the advance instrument this tree actually uses.  The target
              is the text that was actually written, redrawn runes included: no decoder can recover a rune the encipherer
              replaced, so scoring against the author's original would be scoring an erasure channel as a decoder error.
  bar         the redraw reading is inside the search if recovery comes back >= 0.99 with the chosen repair count at or
              near zero.  Anything below that is a real hole and the plan row stays as it is.
  control     the same streams under the *advance* encoder, which the instrument must recover exactly, so a failure in the
              redraw rows cannot be blamed on a broken instrument.
  null        the same decode with the stream shifted by one rune - what a misaligned decode of either reading looks
              like, and the band the recovery and score have to separate from.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_519_stream_repair import encode_stream, stream_from_seed  # noqa: E402
from lane_519b_stream import decode_stream2  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_537_redraw_subsume.json")


def redraw_encode(pt, stream, q=0.8, seed=0):
    """the settled map's rule: on a would-be repeat, redraw the rune and keep the key aligned.

    Returns the ciphertext, the text that was actually written (redrawn runes substituted - the only recoverable
    target), and the indices that were redrawn.
    """
    rng = np.random.default_rng(seed)
    ct, written, redrawn, prev = [], [], [], None
    for i, p in enumerate(pt):
        p = int(p)
        c = (p + int(stream[i])) % N
        if prev is not None and c == prev and rng.random() < q:
            p = int((p + 1 + int(rng.integers(0, N - 1))) % N)
            c = (p + int(stream[i])) % N
            redrawn.append(i)
        ct.append(c)
        written.append(p)
        prev = c
    return np.asarray(ct, dtype=np.int64), np.asarray(written, dtype=np.int64), redrawn


def row(res, tag, **kw):
    res[tag] = kw
    with open(PATH, "w") as fh:
        json.dump({"rows": res}, fh, indent=2, sort_keys=True)
        fh.write("\n")


def mode_selftest(out, lengths=(240, 400), qs=(0.8, 0.5, 0.0), seeds=(0, 3301, 5, 7, 11, 13)):
    QLOG = pscreen.mixture()
    res = out.setdefault("rows", {})
    for length in lengths:
        pt = np.asarray(l477.cleartext(length + 40), dtype=np.int64)[:length]
        for q in qs:
            for seed in seeds:
                tag = "redraw/L%d/q%.1f/s%d" % (length, q, seed)
                if tag in res:
                    continue
                st = stream_from_seed(seed, length + 200)
                ct, written, redrawn = redraw_encode(pt, st, q=q, seed=seed)
                text, score, nr = decode_stream2(ct, st, QLOG)
                rec = float(np.mean(text == written))
                shifted = np.concatenate(([st[0]], st[:-1]))
                _, sc_shift, _ = decode_stream2(ct, shifted, QLOG)
                row(res, tag, length=int(length), q=q, seed=int(seed), redrawn=len(redrawn),
                    recovery=round(rec, 4), repairs_found=int(nr),
                    per_window=round(float(score) / max(1, length - 3), 4),
                    shifted_per_window=round(float(sc_shift) / max(1, length - 3), 4))
                print("%-24s redrawn %3d  recovery %.4f  repairs found %3d  per window %8.4f  shifted %8.4f"
                      % (tag, res[tag]["redrawn"], rec, nr, res[tag]["per_window"],
                         res[tag]["shifted_per_window"]), flush=True)
    for length in (240,):
        pt = np.asarray(l477.cleartext(length + 40), dtype=np.int64)[:length]
        for seed in seeds[:3]:
            tag = "advance/L%d/s%d" % (length, seed)
            if tag in res:
                continue
            st = stream_from_seed(seed, length + 200)
            ct, reps = encode_stream(pt, st, reps=0.85, seed=17)
            text, score, nr = decode_stream2(ct, st, QLOG)
            row(res, tag, length=int(length), seed=int(seed), q=None, repairs_planted=len(reps),
                recovery=round(float(np.mean(text == pt)), 4), repairs_found=int(nr),
                per_window=round(float(score) / max(1, length - 3), 4))
            print("%-24s repairs %3d  recovery %.4f  repairs found %3d  per window %8.4f"
                  % (tag, len(reps), res[tag]["recovery"], nr, res[tag]["per_window"]), flush=True)
    red = [r for r in res.values() if r.get("q") is not None]
    adv = [r for r in res.values() if r.get("q") is None]
    print("\nredraw rows %d: recovery min %.4f max %.4f; repairs found max %d; score band %.4f to %.4f"
          % (len(red), min(r["recovery"] for r in red), max(r["recovery"] for r in red),
             max(r["repairs_found"] for r in red), min(r["per_window"] for r in red),
             max(r["per_window"] for r in red)))
    if adv:
        print("advance control %d rows: recovery min %.4f" % (len(adv), min(r["recovery"] for r in adv)))
    return 0


def main(argv):
    if len(argv) < 2 or argv[1] != "selftest":
        raise SystemExit("usage: lane_537_redraw_subsume.py selftest")
    out = {}
    if os.path.exists(PATH):
        with open(PATH) as fh:
            out = json.load(fh)
    return mode_selftest(out)


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""Lane 519d: where exactly does the stream decoder still lose a rune?

The repair count now matches the encoder exactly on all four fixtures, so what is left is local.  This prints the
mismatched positions next to the true and the found repair positions, which separates three very different causes:
a repair in the first three positions (no quadgram yet), two repairs swapped across a few positions, or a genuinely
ambiguous encoder (two decision paths that produce the same plaintext).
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
from lane_519b_stream import decode_stream2  # noqa: E402
from lane_519_stream_repair import encode_stream, stream_from_seed  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_519d_diag.json")


def score_path(ct, stream, repair_pos, QLOG, p_repair=0.028):
    """the decoder's own objective, evaluated on a given repair set"""
    ct = np.asarray(ct, dtype=np.int64)
    reps = set(repair_pos)
    s = 0.0
    j = 0
    text = []
    for i in range(len(ct)):
        d = 1 if i in reps else 0
        text.append(int((int(ct[i]) - int(stream[i + j])) % N))
        j += d
        s += np.log(p_repair) if d else np.log(1.0 - p_repair)
        if i >= 3:
            q = (text[i - 3], text[i - 2], text[i - 1], text[i])
            s += float(QLOG[q[0] * N ** 3 + q[1] * N ** 2 + q[2] * N + q[3]])
    return s, text


def main():
    QLOG = pscreen.mixture()
    pt = np.asarray(l477.cleartext(240), dtype=np.int64)
    out = {}
    for seed in (0, 3301):
        for reps in (0.8, 1.0):
            tag = "%d@%.1f" % (seed, reps)
            stream = stream_from_seed(seed, len(pt) + 40)
            ct, repairs = encode_stream(pt, stream, reps=reps, seed=7 + seed)
            text, sc, nr, kinds = decode_stream2(ct, stream, QLOG, return_kinds=True)
            found = [i for i, k in enumerate(kinds) if k]
            wrong = [i for i in range(len(pt)) if int(text[i]) != int(pt[i])]
            s_true, _ = score_path(ct, stream, repairs, QLOG)
            s_found, _ = score_path(ct, stream, found, QLOG)
            row = dict(repairs=repairs, found=found, wrong=wrong, recovery=round(float(np.mean(text == pt)), 4),
                       score_true=round(s_true, 2), score_found=round(s_found, 2),
                       true_first3=[r for r in repairs if r < 3], pos_sets_equal=sorted(repairs) == sorted(found))
            out[tag] = row
            print("%-9s rec %.4f  score true %.1f found %.1f  |rep|=|found| %s  wrong %d at %s"
                  % (tag, row["recovery"], s_true, s_found, row["pos_sets_equal"], len(wrong), wrong[:12]))
            print("          true %s\n          found %s" % (repairs, found))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

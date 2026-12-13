"""Lane 542: the six-rune pool re-read under the exact repair decoder, at one block.

Why this lane exists.  Six-rune keys were closed by climbing a landscape that the repair encoder had already distorted
(K-EX-41, K-COR-53/54), not by the exact mechanism.  An outside audit's addendum (intake 6, item C) reports the exact
re-read over 6 640 candidates from the lane 417 pools and finds nothing; its artifacts are not in this tree, so the claim is
unverified here and this lane reproduces it at one block, which is the smallest honest unit of the question.

Two things had to be established first, and both are cheap:

  the index convention   lane_417 stores a candidate as [index, score] with no key beside it, so the mapping from index to
                         runes had to be recovered before any candidate could be decoded.  It is recovered here by taking the
                         artifact's own winner key and asking which of the two base-29 conventions lands in the stored pool -
                         a check with no ambiguity, since a random 6-rune index lands in a 4000-of-594-million pool with
                         probability 7e-6.
  the gate               the decoder must recover a plant enciphered with the same repeated key under the repair rule, or no
                         corpus number from it counts.

Pre-registered:

  instrument  decode_stream2 with the six-rune key repeated as the stream - a periodic key read by the repair decoder, which
              is precisely the combination K-EX-41 did not test.
  candidates  the block's own pool, best-first, as many as the budget allows; the pool is the top 4000 of the complete
              29^6 enumeration, so this is a re-read of the strong end of an enumerated space, not a sample of it.
  bar         a hit is a candidate whose per-window score reaches the plant's within 0.05.  Everything else is a null with a
              gap, and the gap is reported for the best candidate rather than an average.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_477_drift_decode as l477  # noqa: E402
import lane_520_families as l520  # noqa: E402
import pscreen  # noqa: E402
from lane_519_stream_repair import encode_stream  # noqa: E402
from lane_519b_stream import decode_stream2  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_542_six_repair.json")


def pool_path(page):
    return os.path.join(HERE, "lane_417_page%d_shard0.json" % page)


def index_to_key(index, L, big_endian=True):
    k = []
    for i in range(L):
        if big_endian:
            k.append((index // (N ** (L - 1 - i))) % N)
        else:
            k.append((index // (N ** i)) % N)
    return k


def convention(page):
    """which base-29 convention the pool uses, decided by the artifact's own winner key"""
    d = json.load(open(pool_path(page)))
    L = int(d["L"])
    pool = {int(i) for i, _ in d["pool"]}
    key = d["winner"]["key"]
    cands = {}
    for be in (True, False):
        idx = 0
        for i, r in enumerate(key):
            idx += int(r) * (N ** ((L - 1 - i) if be else i))
        cands["big_endian" if be else "little_endian"] = (idx, idx in pool)
    return L, key, cands


def repeated(key, length):
    reps = int(np.ceil((length + 4) / float(len(key))))
    return np.asarray((key * reps)[:length + 4], dtype=np.int64)


def gate(QLOG, key, length):
    pt = np.asarray(l477.cleartext(length + 40), dtype=np.int64)[:length]
    st = repeated(key, length + 4)
    ct, reps = encode_stream(pt, st, reps=0.85, seed=542)
    text, score, nr = decode_stream2(ct, repeated(key, len(ct) + 4), QLOG)
    return dict(recovery=round(float(np.mean(text == pt)), 4), repairs=len(reps), found=int(nr),
                per_window=round(float(score) / max(1, len(ct) - 3), 4))


def main(argv):
    page = int(argv[1]) if len(argv) > 1 else 16
    topn = int(argv[2]) if len(argv) > 2 else 200
    L, winner_key, cands = convention(page)
    print("convention check on page %d (L=%d): %s" % (page, L, cands), flush=True)
    be = [k for k, v in cands.items() if v[1]]
    if not be:
        raise SystemExit("neither convention lands in the pool - the mapping is not recoverable from the artifact")
    big = be[0] == "big_endian"
    print("using %s" % ("big_endian" if big else "little_endian"), flush=True)
    d = json.load(open(pool_path(page)))
    QLOG = pscreen.mixture()
    all_pages = l520.pages_ct()
    ct = np.asarray(all_pages[page], dtype=np.int64)
    g = gate(QLOG, winner_key, len(ct))
    print("gate with the artifact's own winner key: %s" % g, flush=True)
    out = dict(page=page, L=L, convention="big_endian" if big else "little_endian", gate=g, candidates=topn, cells={})
    best = (-1e9, None, None)
    for idx, screen_score in sorted(d["pool"], key=lambda t: -t[1])[:topn]:
        key = index_to_key(int(idx), L, big)
        st = repeated(key, len(ct) + 4)
        _, score, nr = decode_stream2(ct, st, QLOG)
        w = float(score) / max(1, len(ct) - 3)
        out["cells"][str(idx)] = dict(key=key, screen=round(float(screen_score), 4), per_window=round(w, 4),
                                      repairs=int(nr))
        if w > best[0]:
            best = (w, key, int(idx))
    out["best"] = dict(per_window=round(best[0], 4), key=best[1], index=best[2], gate_per_window=g["per_window"],
                       gap=round(g["per_window"] - best[0], 4))
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print("\n%d candidates read; best %s at %8.4f against a plant of %8.4f, gap %+.4f"
          % (len(out["cells"]), best[1], best[0], g["per_window"], out["best"]["gap"]), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

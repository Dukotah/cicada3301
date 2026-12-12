"""The 256-byte payload as a drifting pad: scan every phase against every page with the fast screen, then certify.

K-EX-28 excluded the rigid reading of K-OPEN-15 by the lag-256 coincidence test, which has no power once the anti-repeat
filter makes the alignment drift.  The gap is testable cheaply if the scan is done with the screen rather than with the
dynamic program: for each body block and each of the payload's 256 phases, decode rigidly - p = c - pad[phase + i] - and
score rune quadgrams, in four conventions (byte mod 29, its complement, and each reversed).  That is 61 440 decodes of a
couple of hundred runes, which numpy does in seconds; a hit is then re-checked with the repair decoder, which is what the
drifting mechanism actually needs.  The null is the same scan with random 256-byte pads, so the bar is measured and not
assumed.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import qscreen  # noqa: E402
from lane_318_four_keys import dp_key  # noqa: E402

N = 29
CLEARTEXT = {1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 73}
PAD_CANDIDATES = ("analysis/pp49_51/canon_256.bin", "data/pp49_51/canon_256.bin")
NULL_PADS = 200


def load_pad():
    for rel in PAD_CANDIDATES:
        path = os.path.join(m264.LP, rel)
        if os.path.exists(path):
            return open(path, "rb").read()
    return None


def scan(seq, pads, QLOG):
    """best over phases of the quadgram score of p = c - pad[phase + i], for every pad given"""
    n = len(seq)
    best = np.full(pads.shape[0], -1e18)
    for phase in range(256):
        stream = np.take(pads, (phase + np.arange(n)) % 256, axis=1)
        p = (seq[None, :] - stream) % N
        q = QLOG[p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]].mean(axis=1)
        best = np.maximum(best, q)
    return best


def main():
    raw = load_pad()
    if raw is None:
        print("payload not found")
        return 1
    QLOG = qscreen.quad_table()
    base = np.array([b % N for b in raw], dtype=np.int16)
    variants = {"mod29": base, "mod29_neg": (-base) % N,
                "mod29_reversed": base[::-1].copy(), "mod29_neg_reversed": ((-base) % N)[::-1].copy()}
    pages = m277.parse_master()
    IDX = m277.IDX
    targets = [n for n in range(1, len(pages) + 1) if n not in CLEARTEXT and len(pages[n - 1]) >= 40]
    print("blocks", len(targets), flush=True)
    out = {"blocks": len(targets), "null_pads": NULL_PADS, "variants": {}}
    rng = np.random.default_rng(4242)
    null_pads = rng.integers(0, N, size=(NULL_PADS, 256)).astype(np.int16)

    for name, pad in variants.items():
        rows = []
        for n in targets:
            seq = np.array([IDX[ch] for ch in pages[n - 1]], dtype=np.int16)
            sc = scan(seq, np.stack([pad]), QLOG)[0]
            null = scan(seq, null_pads, QLOG)
            rows.append({"block": n, "phase_score": round(float(sc), 4),
                         "null_mean": round(float(null.mean()), 4), "null_sd": round(float(null.std(ddof=1)), 4),
                         "z": round(float((sc - null.mean()) / null.std(ddof=1)), 2),
                         "null_max_over_pads": round(float(null.max()), 4),
                         "beats_all_null_pads": bool(sc > null.max())})
        rows.sort(key=lambda r: -r["z"])
        out["variants"][name] = {"top": rows[:4], "blocks_beating_null_max": sum(1 for r in rows if r["beats_all_null_pads"]),
                                 "max_z": rows[0]["z"]}
        print(name, "max z", rows[0]["z"], "block", rows[0]["block"],
              "beats null max:", rows[0]["beats_all_null_pads"], flush=True)

    # certify the two best candidates with the repair decoder, and a random pad as control
    LOG = m264.bigram_table().reshape(N, N).astype(np.float64)
    best_name = max(out["variants"], key=lambda k: out["variants"][k]["max_z"])
    best_block = out["variants"][best_name]["top"][0]["block"]
    seq = np.array([IDX[ch] for ch in pages[best_block - 1]], dtype=np.int32)
    pad = list(int(x) for x in variants[best_name])
    out["certify"] = {"variant": best_name, "block": best_block,
                      "dp_score_payload": round(float(dp_key(seq, pad, LOG)[0]), 4),
                      "dp_score_random": round(float(dp_key(seq, list(int(x) for x in rng.integers(0, N, 256)),
                                                           LOG)[0]), 4)}
    print(out["certify"], flush=True)
    with open(os.path.join(m264.LP, "analysis", "lane_378_payload_pad.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

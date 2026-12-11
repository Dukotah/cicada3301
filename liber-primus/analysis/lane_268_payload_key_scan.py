"""Lane 268: the 256-byte payload as a repeating key, all rotations, with a control.

K-EX-28 rejected a rigid period-256 key from the autocorrelation of the ciphertext,
which does not actually follow from a periodic key: c = p + k has period 256 only
if p does.  The direct test is to apply the payload as a key at every one of its
256 rotations and ask whether any decode is English.  This lane does that on all
six unsolved LP2 files, both signs, with the bigram scorer validated in lane 265,
and then repeats the whole sweep on a planted page enciphered with the same
payload key so a clean result means something.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402

THRESHOLD = -3.5
FILES = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
         "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]


def payload_key():
    b = open(os.path.join(m264.LP, "analysis/pp49_51/canon_256.bin"), "rb").read()
    if len(b) != 256:
        raise SystemExit("payload is not 256 bytes")
    return np.array([x % 29 for x in b], dtype=np.int32)


def sweep_rotations(c, K256, TAB):
    """every rotation of the periodic payload key, both signs"""
    n = len(c)
    best = []
    for r in range(256):
        key = np.resize(np.roll(K256, -r), n).astype(np.int32)
        for sign in (-1, 1):
            d = (c + sign * key) % 29
            s = float(TAB[(d[:-1] * 29 + d[1:])].mean())
            best.append({"rotation": r, "sign": sign, "score": round(s, 4),
                         "text": "".join(m264.STD[x] for x in d[:60])})
    best.sort(key=lambda r: -r["score"])
    return best


def main():
    TAB = m264.bigram_table()
    K256 = payload_key()
    out = {"payload": "analysis/pp49_51/canon_256.bin", "threshold": THRESHOLD,
           "rotations": 256, "pages": {}}

    for f in FILES:
        c = np.array(m264.runes(os.path.join(m264.LP, "data/sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        b = sweep_rotations(c, K256, TAB)
        out["pages"][f] = {"runes": int(len(c)), "top": b[:3], "hit": b[0]["score"] > THRESHOLD}

    # control: English enciphered with the payload key at rotation 137 must come back
    txt = open(os.path.join(m264.LP, "data/kjv.txt"), encoding="utf-8", errors="ignore").read(3000)
    P = np.array(m264.to_idx(txt)[:1500], dtype=np.int32)
    key = np.resize(np.roll(K256, -137), len(P)).astype(np.int32)
    plant = ((P + key) % 29).astype(np.int32)
    b = sweep_rotations(plant, K256, TAB)
    out["control"] = {"planted_rotation": 137, "english_score": round(float(TAB[(P[:-1] * 29 + P[1:])].mean()), 4),
                      "best": b[:3], "recovered": b[0]["rotation"] == 137 and b[0]["sign"] == -1}

    hits = [f for f, r in out["pages"].items() if r["hit"]]
    out["pages_with_english"] = hits
    print(json.dumps(out, ensure_ascii=False, indent=1))
    with open(os.path.join(m264.LP, "analysis/lane_268_payload_key_scan.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0 if (not hits and out["control"]["recovered"]) else 2


if __name__ == "__main__":
    sys.exit(main())

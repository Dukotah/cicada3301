"""The gate a claimed decode has to pass, and the gate's own plant-and-recover test.

Every near-miss in this campaign's history failed one of two things: it did not score like plaintext on an instrument whose
power had been measured, or it was never checked against a construction that should have been found.  So the gate is two
checks, and it is only worth having because it is applied to a page whose decode is known:

  1. page screen   - count the twelve-rune windows of the decode that pass the stronger recognizer at a 1% per-window
                     false-positive rate (threshold 1.786, lane 523).  Genuine plaintext pages read 4.4-12.4%; a wrong
                     key on a page known to be English reads 0%.
  2. instrument power at this length - decipher a plant of the same length built the same way, and require the same
                     pipeline to recover it.  A page whose plant fails is not read: a null from an instrument without
                     power says nothing (K-INST-126, and the keyskip closure that had to be withdrawn).

    python3 analysis/gate_decode.py --self-test
    python3 analysis/gate_decode.py --label 03.jpg --key DIVINITY

The self-test is the point: the true key of 03.jpg must pass, and forty random twelve-rune keys on the same page must
fail.  A gate that cannot tell those apart is decoration.
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
ROOT = os.path.dirname(LP)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))
sys.path.insert(0, os.path.join(ROOT, "challenges", "examples"))

import pscreen  # noqa: E402
from lane_514_repair_hmm import decode_repair  # noqa: E402

N = 29
L_WINDOW = 12
THRESHOLD = 1.786      # 1% per-window FPR, calibrated on 12 001 negatives in lane 523
PASS_RATE = 0.03       # the lowest a genuine plaintext page has read here is 4.4%, so 3% is a floor, not a target
PLANT_MIN_RECOVERY = 0.99


def load_scorer():
    import importlib.util
    p = os.path.join(ROOT, "challenges", "examples", "c2_llr_luxia.py")
    spec = importlib.util.spec_from_file_location("c2_llr_luxia", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.score


def screen(score, seq):
    seq = [int(x) for x in seq]
    if len(seq) < L_WINDOW:
        return dict(passes=0, windows=0, rate=0.0)
    hits = sum(1 for i in range(len(seq) - L_WINDOW + 1) if score(seq[i:i + L_WINDOW]) > THRESHOLD)
    total = len(seq) - L_WINDOW + 1
    return dict(passes=hits, windows=total, rate=round(hits / total, 4))


def plant_power(score, QLOG, length, seed=3101):
    """encipher the book's own cleartext with a known periodic key and the repair rule, then read it back"""
    import lane_477_drift_decode as l477
    from lane_513_gate_fixture import encode_repair
    rng = np.random.default_rng(seed)
    pt = np.asarray(l477.cleartext(length + 40))[:length].astype(np.int64)
    key = np.asarray(rng.integers(0, N, 12), dtype=np.int64)
    ct, repairs = encode_repair(pt, key, reps=0.85, seed=seed)
    text, _, _ = decode_repair(ct, key, QLOG)
    recovery = float(np.mean(np.asarray(text) == pt))
    sc = screen(score, text)
    return dict(recovery=round(recovery, 4), repairs=len(repairs),
                screen=sc, power=bool(recovery >= PLANT_MIN_RECOVERY and sc["rate"] >= PASS_RATE))


def check(score, QLOG, ct, key):
    text, sc0, phi = decode_repair(np.asarray(ct, dtype=np.int64), np.asarray(key, dtype=np.int64), QLOG)
    s = screen(score, text)
    p = plant_power(score, QLOG, len(ct))
    verdict = "PASS" if (s["rate"] >= PASS_RATE and p["power"]) else ("NO POWER" if not p["power"] else "FAIL")
    return dict(screen=s, plant=p, verdict=verdict, per_window=round(float(sc0) / max(1, len(ct) - 3), 4))


def page(score, QLOG, label, keyword):
    from lp import corpus, gematria as gp
    p = corpus.page_by_label(label)
    runes = [ch for ch in p["runes"] if ch in gp.RUNE_TO_IDX]
    ct = np.asarray([gp.RUNE_TO_IDX[ch] for ch in runes], dtype=np.int64)
    key = np.asarray([int(x) for x in gp.keyword_to_indices(keyword)], dtype=np.int64)
    return ct, key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--label")
    ap.add_argument("--key")
    ap.add_argument("--random-keys", type=int, default=40)
    a = ap.parse_args()
    score = load_scorer()
    QLOG = pscreen.mixture()

    if a.self_test:
        ct, key = page(score, QLOG, "03.jpg", "DIVINITY")
        true_row = check(score, QLOG, ct, key)
        print("03.jpg with its true key: screen %d/%d = %.3f, plant power %s, verdict %s"
              % (true_row["screen"]["passes"], true_row["screen"]["windows"], true_row["screen"]["rate"],
                 true_row["plant"]["power"], true_row["verdict"]), flush=True)
        rng = np.random.default_rng(3102)
        passed = 0
        worst = None
        for _ in range(a.random_keys):
            k = np.asarray(rng.integers(0, N, len(key)), dtype=np.int64)
            r = check(score, QLOG, ct, k)
            if r["verdict"] == "PASS":
                passed += 1
            if worst is None or r["screen"]["rate"] > worst["screen"]["rate"]:
                worst = r
        print("random keys: %d of %d passed the screen gate (worst rate %.3f)"
              % (passed, a.random_keys, worst["screen"]["rate"]), flush=True)
        ok = true_row["verdict"] == "PASS" and passed == 0
        print("\nself-test: true key %s, wrong keys %d/%d - %s"
              % (true_row["verdict"], passed, a.random_keys,
                 "the gate separates them" if ok else "THE GATE DOES NOT SEPARATE THEM"))
        return 0 if ok else 1

    if a.label and a.key:
        ct, key = page(score, QLOG, a.label, a.key)
        r = check(score, QLOG, ct, key)
        print(json.dumps(r, indent=2))
        return 0 if r["verdict"] == "PASS" else 1
    raise SystemExit("--self-test, or --label and --key")


if __name__ == "__main__":
    sys.exit(main())

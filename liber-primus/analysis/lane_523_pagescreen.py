"""Lane 523: a page-level plaintext screen built on the C2 recognizer - and every stored decode put through it.

Lane 523 exists because of K-INST-152: our own screens read 0.408 TPR at 1% FPR on short windows where the upstream C2
recognizer reads 0.621, and every negative in this map about twelve- and fifteen-rune keys was produced with the weaker
one.  A per-window score is not what a page-level question needs, though.  What it needs is a count: in a genuine
plaintext page of n runes, a recognizer of power p should flag about p*(n-L+1) windows at the 1% operating point, while a
wrong decode flags about 1% of them.  That gap is enormous - at L=12 and n around 250, a real page gives ~150 passes and a
wrong one gives ~2.5 - so the count is a decisive test even at 0.5 power, and it does not need a threshold tuned per page.

The controls, in the order they can fail:
  * the threshold is calibrated on the checker's own negatives (uniform runes and shuffles of real text) at 1% FPR;
  * the book's own cleartext must pass: 03/04/14 read what they read, so a screen that cannot see them is broken;
  * uniform runes and a shuffle of the cleartext must sit at ~1%, or the threshold is wrong;
  * only then are the unsolved blocks read, each both raw (ciphertext - the null in its purest form) and decoded with
    the best key the corpus lanes stored for it.

A hit is a page whose decode passes far above its own ciphertext's count and above the null band; nothing less.
"""
import json
import os
import random
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
ROOT = os.path.dirname(LP)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))
sys.path.insert(0, os.path.join(ROOT, "challenges"))
sys.path.insert(0, os.path.join(ROOT, "challenges", "examples"))

import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import lane_477_drift_decode as l477  # noqa: E402
from lp import corpus  # noqa: E402

PATH = os.path.join(HERE, "lane_523_pagescreen.json")
CORPUS = os.path.join(HERE, "lane_503_corpus.json")
N = 29
L = 12
FPR = 0.01


def load_scorer():
    """the C2 submission, imported in-process: this is our own tree, and the calibration below is what isolates it"""
    import importlib.util
    p = os.path.join(ROOT, "challenges", "examples", "c2_llr_luxia.py")
    spec = importlib.util.spec_from_file_location("c2_llr_luxia", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.score


def threshold(score, pool, rng, n=4000, length=L):
    """pool is one long rune sequence: windows of it are the positives, and negatives are uniform runes plus shuffles"""
    neg = []
    for _ in range(n):
        i = rng.randrange(len(pool) - length)
        w = [int(x) for x in pool[i:i + length]]
        neg.append(score(w))
        neg.append(score(rng.sample(w, length)))
        neg.append(score([rng.randrange(N) for _ in range(length)]))
    neg.append(0.0)
    neg.sort()
    return float(neg[int((1 - FPR) * len(neg))]), len(neg)


def count_passes(score, seq, thr, length=L):
    seq = [int(x) for x in seq]
    if len(seq) < length:
        return 0, 0
    hits = 0
    total = 0
    for i in range(len(seq) - length + 1):
        total += 1
        if score(seq[i:i + length]) > thr:
            hits += 1
    return hits, total


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    score = load_scorer()
    rng = random.Random(523)
    IDX = l384.IDX
    pages = l384.m277.parse_master()

    # control pool: the book's own cleartext, which is real English by construction
    pool = [int(x) for x in np.asarray(l477.cleartext(4000), dtype=np.int64)]
    thr, nneg = threshold(score, pool, rng)
    out["threshold"] = dict(value=round(thr, 4), length=L, fpr=FPR, negatives=nneg)
    print("threshold at 1%% FPR over %d negative windows: %.4f" % (nneg, thr), flush=True)

    def page_row(seq, tag):
        h, t = count_passes(score, seq, thr)
        row = dict(passes=h, windows=t, rate=round(h / max(t, 1), 4))
        out.setdefault("control", {})[tag] = row
        print("  %-22s %4d/%4d = %.3f" % (tag, h, t, row["rate"]), flush=True)
        return row

    print("controls:", flush=True)
    for label in ("03.jpg", "04.jpg", "14.jpg"):
        try:
            txt = (corpus.page_by_label(label).get("plaintext") or "").upper()
        except Exception:
            continue
        if not txt:
            continue
        seq = [int(x) for x in l384.names_to_idx("".join(ch for ch in txt if ch.isalpha()))]
        page_row(seq, "cleartext " + label)
    page_row([rng.randrange(N) for _ in range(240)], "uniform 240")
    page_row(rng.sample(pool[:240], 240), "shuffled cleartext")
    page_row(pool[:240], "cleartext run (240)")

    # the unsolved blocks: raw, and decoded with the best key the corpus lanes stored
    keys = {}
    if os.path.exists(CORPUS):
        cd = json.load(open(CORPUS))
        for tag, row in (cd.get("rows") or {}).items():
            pg = int(row["page"])
            prev = keys.get(pg)
            if prev is None or row["score"] > prev["score"]:
                keys[pg] = dict(score=row["score"], length=int(row["length"]), key=row["key"])
    out["storage"] = dict(pages_with_keys=len(keys), lengths=sorted({v["length"] for v in keys.values()}))
    print("\nunsolved blocks (%d with a stored key):" % len(keys), flush=True)

    res = out.setdefault("pages", {})
    for p in l417.unsolved():
        ct = np.asarray([IDX[c] for c in pages[p - 1] if c in IDX], dtype=np.int64)
        if len(ct) < L + 5:
            continue
        row = dict(len=int(len(ct)))
        h, t = count_passes(score, ct, thr)
        row["raw"] = [h, t]
        k = keys.get(int(p))
        if k:
            # the stored key is the Latin transliteration; IDX is keyed by rune glyphs, so go through names_to_idx
            key = np.asarray([int(x) for x in l384.names_to_idx(k["key"])], dtype=np.int64)
            if len(key) >= 3:
                from lane_514_repair_hmm import decode_repair
                import pscreen
                text, sc, phi = decode_repair(ct, key, pscreen.mixture())
                h2, t2 = count_passes(score, text, thr)
                row["decoded"] = [h2, t2]
                row["key_len"] = int(k["length"])
                row["repair_score"] = round(float(sc), 2)
        res[str(p)] = row
        print("  page %2d len %3d  raw %3d/%3d  decoded %s"
              % (p, row["len"], row["raw"][0], row["raw"][1], row.get("decoded")), flush=True)

    raws = [v["raw"][0] / max(v["raw"][1], 1) for v in res.values()]
    decs = [v["decoded"][0] / max(v["decoded"][1], 1) for v in res.values() if "decoded" in v]
    out["summary"] = dict(raw_mean=round(float(np.mean(raws)), 4), raw_max=round(float(np.max(raws)), 4),
                          decoded_mean=round(float(np.mean(decs)), 4) if decs else None,
                          decoded_max=round(float(np.max(decs)), 4) if decs else None,
                          pages=len(res))
    print("\nraw pass-rate mean %.4f max %.4f | decoded mean %s max %s"
          % (out["summary"]["raw_mean"], out["summary"]["raw_max"],
             out["summary"]["decoded_mean"], out["summary"]["decoded_max"]))

    # the control the synthetic nulls cannot give: the whole pipeline on a solved page with wrong keys
    # decode 03.jpg with random twelve-rune keys through the repair decoder, then screen the decode - the pass
    # count this produces is the false-positive rate of the instrument we actually use on the book
    label = "03.jpg"
    try:
        txt = (corpus.page_by_label(label).get("plaintext") or "").upper()
    except Exception:
        txt = ""
    if txt:
        ct3 = np.asarray([int(x) for x in l384.names_to_idx("".join(ch for ch in txt if ch.isalpha()))], dtype=np.int64)
        from lane_514_repair_hmm import decode_repair
        import pscreen
        QLOG = pscreen.mixture()
        rates = []
        for trial in range(40):
            wrong = np.asarray([rng.randrange(N) for _ in range(12)], dtype=np.int64)
            text, sc, phi = decode_repair(ct3, wrong, QLOG)
            h, t = count_passes(score, text, thr)
            rates.append(h / max(t, 1))
        out["wrong_key_pipeline"] = dict(page=label, trials=len(rates), mean=round(float(np.mean(rates)), 4),
                                         max=round(float(np.max(rates)), 4),
                                         null_expectation=FPR)
        print("wrong-key pipeline on %s: %d trials, mean %.4f, max %.4f (null %.3f)"
              % (label, len(rates), np.mean(rates), np.max(rates), FPR))
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

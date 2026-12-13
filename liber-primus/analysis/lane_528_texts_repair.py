"""Lane 528: re-read the library as a running key, with the repair mechanism and the stronger screen.

This is the one closed door whose instrument predates the mechanism.  K-EX-03 closed additive running keys over ~200
texts "skip-aware, both signs, both atbash, all offsets" - but with the pre-132 skip model and a quadgram score.  Two
things have changed since: the mechanism is a repair (K-INST-132) with an exact decoder (K-INST-147), and the screen is
0.62-power rather than 0.408 (K-INST-152).

Why a screen rather than a full decode per offset: under a running key the plaintext is c_i - s_{i+r}, so a twelve-rune
window with no repair inside is exactly a rigid subtraction.  With repairs at ~2.8% of positions, a window of twelve is
clean about 70% of the time, so a genuine running key lights up the recognizer on most windows while a wrong offset lights
it at 1%.  Screening is ~100x cheaper than the Viterbi, so the whole library becomes affordable - and the plant below
checks that the screen actually fires before the sweep is believed.

    python3 analysis/lane_528_texts_repair.py plant        # does the screen fire on a real running key?
    python3 analysis/lane_528_texts_repair.py sweep [pages] [stride] [windows]
"""
import glob
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
ROOT = os.path.dirname(LP)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))
sys.path.insert(0, os.path.join(ROOT, "challenges"))
sys.path.insert(0, os.path.join(ROOT, "challenges", "examples"))
sys.path.insert(0, os.path.join(HERE, "campaign18_skip"))

import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
import skipdecode as sk  # noqa: E402
from lane_519_stream_repair import encode_stream  # noqa: E402

N = 29
L_WINDOW = 12
THRESHOLD = 1.786
PATH = os.path.join(HERE, "lane_528_texts_repair.json")


def load_scorer():
    import importlib.util
    p = os.path.join(ROOT, "challenges", "examples", "c2_llr_luxia.py")
    spec = importlib.util.spec_from_file_location("c2_llr_luxia", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.score


def library():
    D = os.path.join(LP, "data")
    fs = sorted(glob.glob(os.path.join(D, "keys", "*.txt"))
                + glob.glob(os.path.join(D, "keys", "armada18", "*.txt"))
                + glob.glob(os.path.join(D, "keys", "armada19", "*.txt"))
                + [os.path.join(D, "kjv.txt")])
    out = []
    for f in fs:
        try:
            raw = open(f, encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        idx = np.asarray(sk.eng_to_idx(raw), dtype=np.int64)
        if len(idx) >= 400:
            out.append((os.path.basename(f), idx))
    return out


def pages_ct():
    pages = l384.m277.parse_master()
    return {int(p): np.asarray([l384.IDX[c] for c in pages[p - 1] if c in l384.IDX], dtype=np.int64)
            for p in l417.unsolved()}


def windows_of(ct, stream, offset, sign, count, step=40):
    """the cheap statistic: mean score of `count` rigid windows of p = c -/+ s at this offset.

    Mean rather than max because a genuine running key should be consistently readable across the page, while a wrong
    offset gets one lucky window now and then - the plant in mode_plant measures exactly that difference.
    """
    score = SCORE
    n = len(ct)
    vals = []
    for start in range(0, max(1, n - L_WINDOW), step):
        if len(vals) >= count:
            break
        pos = start
        j = offset + pos
        if j + L_WINDOW > len(stream):
            break
        seg = stream[j:j + L_WINDOW]
        p = [(int(ct[pos + t]) - int(seg[t])) % N for t in range(L_WINDOW)] if sign > 0 else \
            [(int(seg[t]) - int(ct[pos + t])) % N for t in range(L_WINDOW)]
        vals.append(score([int(x) for x in p]))
    if not vals:
        return -1e9, 0, 0
    return float(np.mean(vals)), int(sum(1 for v in vals if v > THRESHOLD)), len(vals)


SCORE = None


def mode_plant(pages, out):
    """build a ciphertext whose key IS a library text at a known offset, then check the screen finds that offset"""
    global SCORE
    SCORE = load_scorer()
    lib = library()
    name, text = lib[0]
    page = max(pages, key=lambda p: len(pages[p]))
    ct_len = len(pages[page])
    pt = np.asarray(l477.cleartext(ct_len + 40))[:ct_len].astype(np.int64)
    true_offset = 500
    stream = text[true_offset:true_offset + ct_len + 200]
    if len(stream) < ct_len + 60:
        return 1
    ct, repairs = encode_stream(pt, stream, reps=0.85, seed=528)
    row = dict(text=name, page=int(page), len=int(ct_len), true_offset=true_offset, repairs=len(repairs))
    t0 = time.time()
    span = min(len(text) - ct_len - 20, 1200)
    scores = []
    for off in range(0, span):
        b, h, n = windows_of(ct, text, off, +1, 3)
        scores.append(b)
    arr = np.asarray(scores)
    row["best_offset"] = int(np.argmax(arr))
    row["best_score"] = round(float(arr.max()), 3)
    row["true_score"] = round(float(arr[true_offset]), 3)
    row["rank_of_true"] = int((arr > arr[true_offset]).sum())
    row["null_median"] = round(float(np.median(arr)), 3)
    row["null_max"] = round(float(arr.max(initial=0)), 3)
    row["seconds"] = round(time.time() - t0, 1)
    row["verdict"] = "the screen fires on a real running key" if row["best_offset"] == true_offset or \
                     row["rank_of_true"] < 3 else "the screen does not separate the true offset - stop here"
    print(json.dumps(row, indent=2), flush=True)
    out.setdefault("plant", {})[name] = row
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0 if row["verdict"].startswith("the screen fires") else 1


def mode_sweep(pages, out, page_list, stride, count, top=5):
    """every text at every strided offset, both signs, for the pages named; then confirm the top candidates exactly"""
    global SCORE
    SCORE = load_scorer()
    lib = library()
    rows = out.setdefault("sweep", {})
    print("%d texts, %d pages, stride %d, %d windows per offset" % (len(lib), len(page_list), stride, count), flush=True)
    for page in page_list:
        tag = str(int(page))
        if tag in rows:
            continue
        ct = pages[page]
        t0 = time.time()
        best = []
        for name, text in lib:
            for sign in (+1, -1):
                span = len(text) - len(ct) - 20
                if span < 60:
                    continue
                off_best = (-1e9, -1)
                for off in range(0, span, stride):
                    m, h, n = windows_of(ct, text, off, sign, count)
                    if m > off_best[0]:
                        off_best = (m, off)
                best.append((off_best[0], name, sign, off_best[1]))
        best.sort(reverse=True)
        top_rows = []
        for mean_score, name, sign, off in best[:top]:
            text = dict(lib)[name]
            stream = text[off:off + len(ct) + 60]
            if sign < 0:
                stream = (N - np.asarray(stream)) % N
            from lane_519b_stream import decode_stream2
            t2, s2, nr = decode_stream2(ct, stream, pscreen.mixture())
            top_rows.append(dict(text=name, sign=sign, offset=int(off), mean_score=round(float(mean_score), 4),
                                 decode_per_window=round(float(s2) / max(1, len(ct) - 3), 4), repairs=int(nr)))
        arr = np.asarray([b[0] for b in best])
        rows[tag] = dict(page=int(page), len=int(len(ct)), median=round(float(np.median(arr)), 4),
                         p999=round(float(np.quantile(arr, 0.999)), 4), max=round(float(arr.max()), 4),
                         margin=round(float(arr.max() - np.quantile(arr, 0.999)), 4),
                         top=top_rows, seconds=round(time.time() - t0, 1))
        print("  page %2d  max %.4f  p99.9 %.4f  margin %+.4f  best %s/%+d@%d  decode %8.4f  %.0fs"
              % (page, rows[tag]["max"], rows[tag]["p999"], rows[tag]["margin"], top_rows[0]["text"],
                 top_rows[0]["sign"], top_rows[0]["offset"], top_rows[0]["decode_per_window"],
                 rows[tag]["seconds"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    vals = list(rows.values())
    if vals:
        worst = max(vals, key=lambda v: v["margin"])
        out["summary"] = dict(pages=len(vals), best_margin=round(float(worst["margin"]), 4), best_page=worst["page"],
                              decode_best=round(float(max(v["top"][0]["decode_per_window"] for v in vals)), 4))
        print("\n%d pages: largest margin %+.4f on page %d; best decode anywhere %8.4f per window"
              % (len(vals), out["summary"]["best_margin"], out["summary"]["best_page"], out["summary"]["decode_best"]))
    return 0


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    argv = sys.argv[1:]
    mode = argv[0] if argv else "plant"
    pages = pages_ct()
    if mode == "plant":
        return mode_plant(pages, out)
    if mode == "sweep":
        n_pages = int(argv[1]) if len(argv) > 1 else 2
        stride = int(argv[2]) if len(argv) > 2 else 7
        count = int(argv[3]) if len(argv) > 3 else 5
        ordered = sorted(pages, key=lambda p: -len(pages[p]))[:n_pages]
        return mode_sweep(pages, out, ordered, stride, count)
    raise SystemExit("mode?  plant | sweep [pages] [stride] [windows]")


if __name__ == "__main__":
    sys.exit(main())

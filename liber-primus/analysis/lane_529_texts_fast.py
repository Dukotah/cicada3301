"""Lane 529: the library as a running key, done in two stages so the whole sweep is affordable.

Lane 528 established that the statistic works - with a library text used as the key, the true offset ranks 0 of 1200 -
but running the 0.62-power recognizer inside the offset loop costs ~15 minutes a page, which is ten hours for the book
and too slow to iterate on.  So this lane splits it:

    stage 1 (all offsets, both signs)   a vectorised quadgram score of the rigid difference c -/+ s: nine table lookups
                                        per twelve-rune window, no Python-level scoring at all.  Keeps the top K
                                        candidates per page.
    stage 2 (K candidates only)         the recognizer screen and the exact stream repair decoder, which is what decides.

The plant is the control for both stages: a page enciphered with a library text at a known offset must have that offset
in the kept set, or stage 1 is dropping the truth and the sweep means nothing.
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
PATH = os.path.join(HERE, "lane_529_texts.json")
STEP = 30
WINDOWS = 6
TOPK = 12
_LIB = None
_SCORE = None


def library():
    global _LIB
    if _LIB is not None:
        return _LIB
    D = os.path.join(LP, "data")
    fs = sorted(glob.glob(os.path.join(D, "keys", "*.txt"))
                + glob.glob(os.path.join(D, "keys", "armada18", "*.txt"))
                + glob.glob(os.path.join(D, "keys", "armada19", "*", "*.txt"))
                + glob.glob(os.path.join(D, "keys", "armada19", "*.txt"))
                + [os.path.join(D, "kjv.txt")])
    out = []
    seen = set()
    for f in fs:
        if f in seen or not os.path.isfile(f):
            continue
        seen.add(f)
        raw = open(f, encoding="utf-8", errors="ignore").read()
        idx = np.asarray(sk.eng_to_idx(raw), dtype=np.int64)
        if len(idx) >= 500:
            out.append((os.path.basename(f), idx))
    _LIB = out
    return out


def scorer():
    global _SCORE
    if _SCORE is None:
        import importlib.util
        p = os.path.join(ROOT, "challenges", "examples", "c2_llr_luxia.py")
        spec = importlib.util.spec_from_file_location("c2_llr_luxia", p)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _SCORE = mod.score
    return _SCORE


def stage1(ct, text, sign, QLOG, windows=WINDOWS, step=STEP):
    """vectorised quadgram score of the rigid difference for every offset at once; returns an array over offsets"""
    n = len(ct)
    m = len(text)
    span = m - n - 4
    if span <= step:
        return np.empty(0), 0
    starts = list(range(0, max(1, n - L_WINDOW), step))[:windows]
    acc = np.zeros(span)
    for st in starts:
        seg_ct = np.asarray(ct[st:st + L_WINDOW], dtype=np.int64)
        head = text[st:st + span + L_WINDOW - 1]
        w = np.lib.stride_tricks.sliding_window_view(head, L_WINDOW)[:span]
        p = ((seg_ct[None, :] - w) % N) if sign > 0 else ((w - seg_ct[None, :]) % N)
        idx = p[:, :-3] * N ** 3 + p[:, 1:-2] * N ** 2 + p[:, 2:-1] * N + p[:, 3:]
        acc += QLOG[idx].mean(axis=1)
    return acc / max(1, len(starts)), span


def stage2(ct, text, sign, offset, QLOG):
    """the recognizer screen and then the exact decoder, on one candidate"""
    score = scorer()
    vals = []
    for st in range(0, max(1, len(ct) - L_WINDOW), STEP):
        j = offset + st
        if j + L_WINDOW > len(text):
            break
        seg = text[j:j + L_WINDOW]
        p = [(int(ct[st + t]) - int(seg[t])) % N for t in range(L_WINDOW)] if sign > 0 else \
            [(int(seg[t]) - int(ct[st + t])) % N for t in range(L_WINDOW)]
        vals.append(score([int(x) for x in p]))
    rate = float(np.mean([v > THRESHOLD for v in vals])) if vals else 0.0
    from lane_519b_stream import decode_stream2
    stream = text[offset:offset + len(ct) + 80]
    if sign < 0:
        stream = (N - np.asarray(stream)) % N
    text_out, s2, nr = decode_stream2(ct, stream, QLOG)
    return dict(screen_rate=round(rate, 4), screen_windows=len(vals),
                decode_per_window=round(float(s2) / max(1, len(ct) - 3), 4), repairs=int(nr))


def pages_ct():
    pages = l384.m277.parse_master()
    return {int(p): np.asarray([l384.IDX[c] for c in pages[p - 1] if c in l384.IDX], dtype=np.int64)
            for p in l417.unsolved()}


def mode_plant(out, pages):
    QLOG = pscreen.mixture()
    lib = library()
    name, text = lib[0]
    page = max(pages, key=lambda p: len(pages[p]))
    n = len(pages[page])
    pt = np.asarray(l477.cleartext(n + 40))[:n].astype(np.int64)
    true_offset = 400
    stream = text[true_offset:true_offset + n + 200]
    ct, repairs = encode_stream(pt, stream, reps=0.85, seed=529)
    arr, span = stage1(ct, text, +1, QLOG)
    order = np.argsort(-arr)
    rank = int((arr > arr[true_offset]).sum())
    row = dict(text=name, page=int(page), len=int(n), repairs=len(repairs), true_offset=true_offset,
               rank_of_true=rank, top=order[:5].tolist(), true_score=round(float(arr[true_offset]), 4),
               null_median=round(float(np.median(arr)), 4), span=int(span))
    row["kept"] = bool(rank < TOPK)
    row["verdict"] = ("stage 1 keeps the true offset" if row["kept"] else "stage 1 DROPS the true offset - do not sweep")
    print(json.dumps(row, indent=2), flush=True)
    out["plant"] = row
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0 if row["kept"] else 1


def mode_sweep(out, pages, page_list):
    QLOG = pscreen.mixture()
    lib = library()
    rows = out.setdefault("sweep", {})
    print("%d texts, %d pages" % (len(lib), len(page_list)), flush=True)
    for page in page_list:
        tag = str(int(page))
        if tag in rows:
            continue
        ct = pages[page]
        t0 = time.time()
        cands = []
        for name, text in lib:
            for sign in (+1, -1):
                arr, span = stage1(ct, text, sign, QLOG)
                if not len(arr):
                    continue
                for o in np.argsort(-arr)[:TOPK]:
                    cands.append((float(arr[o]), name, sign, int(o)))
        cands.sort(reverse=True)
        top = cands[:TOPK]
        checked = []
        for sc1, name, sign, off in top:
            text = dict(lib)[name]
            r = stage2(ct, text, sign, off, QLOG)
            r.update(text=name, sign=sign, offset=off, stage1=round(sc1, 4))
            checked.append(r)
        rows[tag] = dict(page=int(page), len=int(len(ct)), stage1_max=round(float(cands[0][0]), 4),
                         stage1_median=round(float(np.median([c[0] for c in cands])), 4),
                         top=checked, seconds=round(time.time() - t0, 1))
        best = max(checked, key=lambda r: r["screen_rate"])
        print("  page %2d  stage1 max %.4f  best screen %.3f (%s/%+d@%d) decode %8.4f  %.0fs"
              % (page, rows[tag]["stage1_max"], best["screen_rate"], best["text"][:28], best["sign"],
                 best["offset"], best["decode_per_window"], rows[tag]["seconds"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    vals = list(rows.values())
    if vals:
        b = max(vals, key=lambda v: max(r["screen_rate"] for r in v["top"]))
        best_row = max(b["top"], key=lambda r: r["screen_rate"])
        out["summary"] = dict(pages=len(vals), best_screen=best_row["screen_rate"], best_page=b["page"],
                              best_text=best_row["text"], best_decode=best_row["decode_per_window"])
        print("\n%d pages: best screen rate %.3f on page %d (%s), its decode %8.4f per window"
              % (len(vals), best_row["screen_rate"], b["page"], best_row["text"][:40], best_row["decode_per_window"]))
    return 0


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    argv = sys.argv[1:]
    mode = argv[0] if argv else "plant"
    pages = pages_ct()
    if mode == "plant":
        return mode_plant(out, pages)
    if mode == "sweep":
        n = int(argv[1]) if len(argv) > 1 else 4
        ordered = sorted(pages, key=lambda p: -len(pages[p]))[:n]
        return mode_sweep(out, pages, ordered)
    raise SystemExit("mode?  plant | sweep [pages]")


if __name__ == "__main__":
    sys.exit(main())

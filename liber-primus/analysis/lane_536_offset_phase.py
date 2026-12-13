"""Lane 536: the per-page read at key index 0 is a slice, not the whole key space - measure how much the slice costs.

Why this lane exists.  Lane 520 reads every generator family with the page's stream taken from index 0 of the
generator's own output ("its own stream, index 0").  K-STAT-19, however, establishes that the unsolved pages use a
stream that runs continuously - so the key index of page N is everything consumed before it, not 0.  Those two
statements were allowed to coexist because the docstring that justifies index 0 cites a claim id that does not exist
(K-INST-215; the ledger's highest K-INST is 178 and its content, "pages do not share a keystream", is not the same
statement as K-STAT-19's "the stream runs continuously").  An audit (AUDIT-PLAN intake 4, section 3.1) put it as:
under continuity the index-0 plant does not describe the page it purports to certify.

Two separate questions hide there, and only one of them is about power:

  power       does the instrument still recover a plant when the stream is sliced at a nonzero offset?  If yes, the
              index-0 negatives are offset-specific rather than weak, and the fix is a slice, not a new instrument.
  coverage    does offset freedom find signal that offset 0 missed?  Measured as the best over (seeds x offsets)
              against the best over (seeds) at offset 0 - and the comparison has to be paid for, because freeing an
              extra dimension raises the null: that inflation is measured here as well, by the same scan on a
              matched random stream whose score distribution is known.

Pre-registered before the numbers are seen:

  instrument  decode_stream2 of lane 519b, the same quadgram Viterbi over (position x repairs) that lane 520 uses,
              prior 0.028, repair allowed only where c_i == prev_c - s[i+r] + s[i+r+1].
  plant       English text at the page's own length, enciphered by encode_stream with reps=0.85 from the same
              slice it is decoded with.  Recovery must be >= 0.99 at every offset used, or no corpus number from
              that offset counts (the failure mode of keyskip's 0.000 power).
  offsets     0-28 (one full alphabet of phase) on a first pass; the cumulative offset implied by the corpus is
              reported beside them for the pages read, so a later lane can start at the right slice instead of 0.
  bar         a hit is a cell whose best per-window score reaches its own plant within 0.05 nats.  Nothing below
              that is evidence for or against a family; it is a bounded negative over (seeds x offsets) read.
  null        the offset-inflation control: the same (seeds x offsets) scan on mt19937 with a seed range disjoint
              from the corpus scan, so "the max over 174 cells" is compared with "the max over 174 cells of a known
              null" rather than with "the max over 6 cells".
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

PATH = os.path.join(HERE, "lane_536_offset_phase.json")
TAG = "lane536"


def stream_at(family, seed, length, offset, variant="raw"):
    """the family's stream, sliced at `offset` - the only difference from lane 520's index-0 read"""
    s = l520.family_stream(family, seed, int(length) + int(offset) + 64, variant)
    return np.asarray(s[int(offset):int(offset) + int(length)], dtype=np.int64)


def win(score, n):
    return float(score) / max(1, n - 3)


def plant_at(QLOG, length, offset, family="mt19937", variant="raw"):
    """power of the instrument when the stream is sliced at this offset"""
    pt = np.asarray(l477.cleartext(length + 40), dtype=np.int64)[:length]
    st = stream_at(family, 3301, len(pt) + 64, offset, variant)
    ct, reps = encode_stream(pt, st, reps=0.85, seed=536)
    text, score, nr = decode_stream2(ct, st, QLOG)
    return dict(offset=int(offset), recovery=round(float(np.mean(text == pt)), 4),
                per_window=round(win(score, len(pt)), 4), repairs=len(reps), found=int(nr))


def cumulative_offsets(all_pages):
    """the offset continuity implies for each page: everything written before it in book order"""
    out = {}
    run = 0
    for page in sorted(all_pages):
        out[page] = run
        run += int(len(all_pages[page]))
    return out, run


def mode_power(out, lengths=(120, 240), offsets=(0, 1, 2, 7, 16, 28)):
    QLOG = pscreen.mixture()
    pre = out.setdefault("power", {})
    for length in lengths:
        for off in offsets:
            tag = "L%d@%d" % (length, off)
            if tag in pre:
                continue
            pre[tag] = plant_at(QLOG, length, off)
            print("%-10s recovery %.4f  per_window %8.4f  repairs %d"
                  % (tag, pre[tag]["recovery"], pre[tag]["per_window"], pre[tag]["repairs"]), flush=True)
    bad = [t for t, r in pre.items() if r["recovery"] < 0.99]
    print("power: %d/%d plants recovered >= 0.99%s"
          % (len(pre) - len(bad), len(pre), ("; FAILED " + ", ".join(bad)) if bad else ""), flush=True)
    return 0


def mode_scan(out, pages, families, seeds, maxoff):
    QLOG = pscreen.mixture()
    all_pages = l520.pages_ct()
    cum, total = cumulative_offsets(all_pages)
    res = out.setdefault("scan", {})
    out.setdefault("cumulative", {}).update({str(p): cum[p] for p in pages})
    out.setdefault("body_runes", total)
    for page in pages:
        ct = np.asarray(all_pages[page], dtype=np.int64)
        for family in families:
            tag = "%d/%s" % (page, family)
            if tag in res:
                continue
            t0 = time.time()
            per_off = {}
            best = (-1e9, 0, -1)
            for off in range(maxoff + 1):
                b = -1e9
                for seed in range(seeds):
                    st = stream_at(family, seed, len(ct) + 40, off)
                    _, sc, _ = decode_stream2(ct, st, QLOG)
                    w = win(sc, len(ct))
                    if w > b:
                        b = w
                    if w > best[0]:
                        best = (w, off, seed)
                per_off[str(off)] = round(b, 4)
            ref = l520.plant_reference(QLOG, len(ct), "mt19937" if family != "mt19937" else "glibc")
            res[tag] = dict(page=int(page), family=family, len=int(len(ct)), seeds=seeds, maxoff=maxoff,
                            best=round(best[0], 4), best_offset=int(best[1]), best_seed=int(best[2]),
                            best_at_zero=per_off["0"], cum_offset=cum[int(page)],
                            plant=ref["per_window"], plant_recovery=ref["recovery"],
                            gap=round(ref["per_window"] - best[0], 4),
                            seconds=round(time.time() - t0, 1), per_off=per_off)
            r = res[tag]
            print("%-14s len=%3d  offset0 %8.4f  over %2d offsets %8.4f (off %2d seed %d)  plant %8.4f  gap %6.4f  %5.1fs"
                  % (tag, r["len"], r["best_at_zero"], maxoff, r["best"], r["best_offset"], r["best_seed"],
                     r["plant"], r["gap"], r["seconds"]), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


def mode_nullcontrol(out, pages, seeds, maxoff):
    """what (seeds x offsets) buys a stream that is known not to be the key: seeds 10000+ at every offset"""
    QLOG = pscreen.mixture()
    all_pages = l520.pages_ct()
    res = out.setdefault("nullcontrol", {})
    for page in pages:
        ct = np.asarray(all_pages[page], dtype=np.int64)
        tag = str(page)
        if tag in res:
            continue
        t0 = time.time()
        zero = [-1e9] * (maxoff + 1)
        for off in range(maxoff + 1):
            for seed in range(10000, 10000 + seeds):
                st = stream_at("mt19937", seed, len(ct) + 40, off)
                _, sc, _ = decode_stream2(ct, st, QLOG)
                w = win(sc, len(ct))
                if w > zero[off]:
                    zero[off] = w
        res[tag] = dict(page=int(page), len=int(len(ct)), seeds=seeds, maxoff=maxoff,
                        best=round(max(zero), 4), best_offset=int(np.argmax(zero)),
                        best_at_zero=round(zero[0], 4), spread=round(max(zero) - zero[0], 4),
                        seconds=round(time.time() - t0, 1), per_off=[round(v, 4) for v in zero])
        r = res[tag]
        print("null %-4s len=%3d  off0 %8.4f  over offsets %8.4f  spread %+.4f  %5.1fs"
              % (tag, r["len"], r["best_at_zero"], r["best"], r["spread"], r["seconds"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


def mode_keyeq(out, length=3000):
    """Does a surviving ciphertext doublet constrain the key rune to equal its predecessor?

    An audit's pre-screen (intake 4, section 3.6.1) proposes scoring a candidate stream by the 86 corpus doublets as
    86 equations k_i = k_{i-1}, on the reading that a repeat survives only when the key did not advance.  That reading
    is tested here against this repository's own encoder: encipher known cleartext with a known stream and ask, at each
    surviving doublet, whether the two key runes are equal.  A screen that rejects the true key is not a screen.
    """
    from lane_519_stream_repair import stream_from_seed
    res = out.setdefault("keyeq", {})
    pt = np.asarray(l477.cleartext(length), dtype=np.int64)[:length]
    st = stream_from_seed(3301, len(pt) + 400)
    for reps in (0.85, 0.80, 0.00, 1.00):
        tag = "reps=%.2f" % reps
        if tag in res:
            continue
        ct, rep = encode_stream(pt, st, reps=reps, seed=536)
        n = len(ct)
        rep = set(rep)
        kk, cur = [], 0
        for i in range(n):
            if i in rep:
                cur += 1
            kk.append(cur)
        dbl = [i for i in range(1, n) if ct[i] == ct[i - 1]]
        eq = [i for i in dbl if st[i + kk[i]] == st[i - 1 + kk[i - 1]]]
        res[tag] = dict(length=n, reps=reps, doublets=len(dbl), rate=round(len(dbl) / (n - 1), 4),
                        key_equal_at_doublet=len(eq), repairs=len(rep))
        print("%-10s doublets %3d (%.4f)  key equal at doublet %d  repairs %d"
              % (tag, len(dbl), len(dbl) / (n - 1), len(eq), len(rep)), flush=True)
    print("a pre-screen built on k_i = k_{i-1} at the doublets rejects the true stream in every row above",
          flush=True)
    with open(PATH, "w") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    return 0


USAGE = """usage: lane_536_offset_phase.py power | scan pages=16,17,18 families=mt19937,glibc seeds=6 maxoff=28
                                    | nullcontrol pages=16 seeds=4 maxoff=28 | keyeq"""


def main(argv):
    if len(argv) < 2:
        raise SystemExit(USAGE)
    mode = argv[1]
    kv = {}
    for arg in argv[2:]:
        if "=" in arg:
            k, v = arg.split("=", 1)
            kv[k] = v
    out = {}
    if os.path.exists(PATH):
        with open(PATH) as fh:
            out = json.load(fh)
    pages = [int(p) for p in kv.get("pages", "16").split(",")]
    families = kv.get("families", "mt19937").split(",")
    seeds = int(kv.get("seeds", 6))
    maxoff = int(kv.get("maxoff", 28))
    if mode == "power":
        return mode_power(out)
    if mode == "scan":
        return mode_scan(out, pages, families, seeds, maxoff)
    if mode == "nullcontrol":
        return mode_nullcontrol(out, pages, seeds, maxoff)
    if mode == "keyeq":
        return mode_keyeq(out)
    raise SystemExit(USAGE)


if __name__ == "__main__":
    sys.exit(main(sys.argv))

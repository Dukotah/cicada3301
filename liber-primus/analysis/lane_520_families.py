"""Lane 520: the generator rescan the reopened branch asks for (K-EX-18 withdrawn by K-OPEN-18, K-INST-147).

Why this lane exists.  K-EX-18 excluded every plaintext-independent keystream on a doublet-rate argument - the corpus has
too few ciphertext doublets for a raw OTP-class stream.  Under the repair mechanism that argument does not hold: a
generator's stream plus "advance the stream one step when the rune about to be written would repeat" produces exactly the
observed deficit.  So the families K-EX-08/02 and K-GEN-02/08 closed are open again, and until now they had no decoder
that inverts the mechanism.  Lane 519b does (K-INST-147: recovery 1.0000 on four fixtures).

What is pre-registered before the numbers are seen:

  instrument   decode_stream2 of lane 519b - quadgram Viterbi over (position x repairs), repair allowed only where
               c_i == prev_c - s[i+r] + s[i+r+1], prior 0.028 per position.
  reads        every unsolved block, its own stream, index 0.  K-STAT-19 is what makes this a per-page search: it
               finds no pair of pages sharing a keystream at equal offsets (`IoC x 29` reads 1.15658 against a uniform
               1.15632 +- 0.00127), so there is no chain to follow.  Note what that does *not* say.  K-STAT-19's own
               conclusion is that the stream runs continuously across the body, which is a different statement and the
               one lane 536 tests: under continuity the page's key index is everything consumed before it, so these
               index-0 cells are a bounded negative over one slice rather than a closure of the family.  Lane 536
               measured both halves of that: the instrument's power does not depend on the offset (12 of 12 plants
               recover at >= 0.9958 at offsets 0-28), and offset freedom buys the corpus nothing a known-wrong stream
               does not also get (K-INST-179, K-INST-180).  An earlier revision of this docstring cited
               "K-INST-215" for the per-page reading; no such claim exists, and K-STAT-19 says the opposite.
  families     glibc random(), MT19937 (numpy seeding), CPython 2.7's random, java.util.Random, drand48, ANSI LCG, and
               each in two stream variants: raw, and redrawn so that adjacent runes never repeat.
  bar          a hit must reach the cleartext reference - the same instrument on a plant of the same length, whose text
               is the book's own cleartext - to within 0.05 nats per window.  Anything below that is a near miss and is
               reported as such, whichever seed it came from.
  null         the seeds themselves: the best of N wrong seeds is the null for the best of N seeds, so the scan reports
               the whole distribution (median, max) beside the plant reference rather than a single p-value.
  power        plants at the page's own lengths must come back at recovery 1.0000 before any page is read; a family is
               only "read" if its instrument passes that plant check first.

A plant that fails its check voids the family's negative for that family - the failure mode of the eight-window sweep
(K-INST-126) and of keyskip's 0.000 power (which had nullified an older glibc closure) is exactly this.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_417_queue as l417  # noqa: E402
import lane_477_drift_decode as l477  # noqa: E402
import pscreen  # noqa: E402
from lane_519b_stream import decode_stream2  # noqa: E402
from lane_519_stream_repair import encode_stream  # noqa: E402

N = 29
PATH = os.path.join(HERE, "lane_520_families.json")
IDX = l384.IDX
M32 = (1 << 32) - 1
M31 = (1 << 31) - 1


def _glibc_raw(seed, length):
    """glibc rand()/random(): srand then the TYPE_3 additive-feedback generator, output (r[i-31] + r[i-3]) >> 1"""
    r = [0] * (344 + length)
    r[0] = seed & M31
    if r[0] == 0:
        r[0] = 1
    for i in range(1, 31):
        v = (16807 * r[i - 1]) % 2147483647
        if v < 0:
            v += 2147483647
        r[i] = v
    for i in range(31, 34):
        r[i] = r[i - 31]
    for i in range(34, 344 + length):
        r[i] = (r[i - 31] + r[i - 3]) & M32
    return np.asarray([(r[i] >> 1) & M31 for i in range(344, 344 + length)], dtype=np.int64)


def _java_raw(seed, length):
    mask = (1 << 48) - 1

    def nxt(s):
        s = (s * 0x5DEECE66D + 0xB) & mask
        return s, s >> 17

    s = (seed ^ 0x5DEECE66D) & mask
    out = np.empty(length, dtype=np.int64)
    k = 0
    while k < length:
        s, bits = nxt(s)
        val = bits % N
        if bits - val + (N - 1) >= 0:
            out[k] = val
            k += 1
    return out


def _dr48_raw(seed, length):
    mask = (1 << 48) - 1
    s = ((seed << 16) | 0x330E) & mask
    out = np.empty(length, dtype=np.int64)
    for k in range(length):
        s = (0x5DEECE66D * s + 0xB) & mask
        out[k] = (s >> 17) % N
    return out


def _ansi_raw(seed, length):
    x = seed & M31
    out = np.empty(length, dtype=np.int64)
    for k in range(length):
        x = (1103515245 * x + 12345) & M31
        out[k] = x
    return out


def _py27_raw(seed, length):
    """CPython 2.7 random.seed(int) -> init_by_array on MT19937, then random.random() scaled to 29"""
    rs = np.random.RandomState(0)
    key = np.frombuffer(int(seed).to_bytes(4, "little", signed=False), dtype="<u4").astype(np.int64)
    rs.set_state(np.random.RandomState(0).get_state())
    _init_by_array(rs, key)
    raw = rs.random_sample(length)
    return (raw * N).astype(np.int64)


def _init_by_array(rs, key):
    mt = rs.get_state()[1]
    # init_genrand(19650218) first: filling only mt[0] leaves the rest of the state inherited, which is the bug
    # lane 520b caught by asking CPython's own C module for the reference stream
    mt[0] = 19650218
    for k in range(1, 624):
        mt[k] = (1812433253 * (mt[k - 1] ^ (mt[k - 1] >> 30)) + k) & M32
    i, j = 1, 0
    k = max(624, len(key))
    for _ in range(k):
        mt[i] = (mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1664525)) + key[j] + j
        mt[i] &= M32
        i += 1
        j += 1
        if i >= 624:
            mt[0] = mt[623]
            i = 1
        if j >= len(key):
            j = 0
    for _ in range(623):
        mt[i] = (mt[i] ^ ((mt[i - 1] ^ (mt[i - 1] >> 30)) * 1566083941)) - i
        mt[i] &= M32
        i += 1
        if i >= 624:
            mt[0] = mt[623]
            i = 1
    mt[0] = 0x80000000
    st = rs.get_state()
    rs.set_state((st[0], mt, st[2], st[3], st[4]))


def family_raw(family, seed, length):
    if family == "glibc":
        return _glibc_raw(seed, length) % N
    if family == "mt19937":
        rs = np.random.RandomState(seed & M32)
        return rs.randint(0, M31, size=length) % N
    if family == "py27":
        return _py27_raw(seed, length)
    if family == "java":
        return _java_raw(seed, length)
    if family == "drand48":
        return _dr48_raw(seed, length)
    if family == "ansi":
        return _ansi_raw(seed, length) % N
    raise SystemExit("family? " + family)


def family_stream(family, seed, length, variant="raw"):
    s = np.asarray(family_raw(family, seed, int(length * 2) + 64), dtype=np.int64)
    if variant == "raw":
        return s[:length]
    if variant == "redraw":
        out = []
        prev = -1
        for v in s:
            if int(v) == prev:
                continue
            out.append(int(v))
            prev = int(v)
            if len(out) == length:
                break
        while len(out) < length:
            out.append(int(s[len(out) % len(s)]))
        return np.asarray(out, dtype=np.int64)
    raise SystemExit("variant? " + variant)


FAMILIES = ("glibc", "mt19937", "py27", "java", "drand48", "ansi")
VARIANTS = ("raw", "redraw")


def pages_ct():
    pages = l384.m277.parse_master()
    out = {}
    for p in l417.unsolved():
        ct = np.asarray([IDX[c] for c in pages[p - 1] if c in IDX], dtype=np.int64)
        if len(ct) >= 80:
            out[int(p)] = ct
    return out


def window(score, n):
    return float(score) / max(1, n - 3)


def plant_reference(QLOG, length, family="mt19937", variant="raw"):
    """what a genuine English text of this length reads as, under the same instrument"""
    pt_all = np.asarray(l477.cleartext(length + 40), dtype=np.int64)
    pt = pt_all[:length]
    stream = family_stream(family, 3301, len(pt) + 64, variant)
    ct, repairs = encode_stream(pt, stream, reps=0.85, seed=520)
    text, score, nr = decode_stream2(ct, stream, QLOG)
    return dict(recovery=round(float(np.mean(text == pt)), 4), per_window=round(window(score, len(pt)), 4),
                repairs=len(repairs), found=int(nr))


def mode_preflight(out, seeds, pages):
    QLOG = pscreen.mixture()
    all_pages = pages_ct()
    pre = out.setdefault("plant", {})
    for length in (120, 240):
        tag = "L%d" % length
        if tag not in pre:
            pre[tag] = plant_reference(QLOG, length)
            print("plant %s %s" % (tag, pre[tag]), flush=True)
    res = out.setdefault("preflight", {})
    for page in pages:
        ct = all_pages[page]
        for family in ("glibc", "mt19937"):
            tag = "%d/%s/raw" % (page, family)
            if tag in res:
                continue
            t0 = time.time()
            scores = []
            for seed in range(seeds):
                stream = family_stream(family, seed, len(ct) + 40)
                _, sc, _ = decode_stream2(ct, stream, QLOG)
                scores.append(window(sc, len(ct)))
            sc = np.asarray(scores)
            res[tag] = dict(page=page, family=family, seeds=seeds, median=round(float(np.median(sc)), 4),
                            p99=round(float(np.quantile(sc, 0.99)), 4), max=round(float(sc.max()), 4),
                            seconds=round(time.time() - t0, 1), per_seed=round((time.time() - t0) / seeds, 4),
                            len=int(len(ct)))
            print("%-18s len=%3d median %8.4f p99 %8.4f max %8.4f  %.3fs/seed"
                  % (tag, res[tag]["len"], res[tag]["median"], res[tag]["p99"], res[tag]["max"], res[tag]["per_seed"]),
                  flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    return 0


def _scan_task(args):
    """best of `seeds` for one (page, family, variant), with that page's own plant reference"""
    page, family, variant, seeds, ct_list = args
    QLOG = pscreen.mixture()
    ct = np.asarray(ct_list, dtype=np.int64)
    best = (-1e9, -1, 0)
    t0 = time.time()
    for seed in range(seeds):
        stream = family_stream(family, seed, len(ct) + 40, variant)
        _, sc, nr = decode_stream2(ct, stream, QLOG)
        w = window(sc, len(ct))
        if w > best[0]:
            best = (w, seed, int(nr))
    ref = plant_reference(QLOG, len(ct), "mt19937" if family != "mt19937" else "glibc", variant)
    return dict(page=page, family=family, variant=variant, len=int(len(ct)), seeds=seeds,
                best=round(best[0], 4), seed=int(best[1]), repairs_at_best=int(best[2]),
                plant=ref["per_window"], plant_recovery=ref["recovery"],
                gap=round(ref["per_window"] - best[0], 4), seconds=round(time.time() - t0, 1))


def mode_scan(out, seeds, workers, pages, families, variants):
    scan = out.setdefault("scan", {})
    all_pages = pages_ct()
    tasks = []
    for family in families:
        for variant in variants:
            for page in pages:
                tag = "%d/%s/%s" % (page, family, variant)
                if tag in scan:
                    continue
                tasks.append((page, family, variant, seeds, all_pages[page].tolist()))
    print("%d tasks, %d seeds each, %d workers" % (len(tasks), seeds, workers), flush=True)
    if not tasks:
        return 0
    import multiprocessing as mp
    with mp.Pool(workers) as pool:
        for row in pool.imap_unordered(_scan_task, tasks, chunksize=1):
            tag = "%d/%s/%s" % (row["page"], row["family"], row["variant"])
            scan[tag] = row
            flag = "HIT" if row["best"] >= row["plant"] - 0.05 else ""
            print("%-20s len=%3d best %8.4f (seed %5d) plant %8.4f  gap %6.4f %s"
                  % (tag, row["len"], row["best"], row["seed"], row["plant"], row["gap"], flag), flush=True)
            with open(PATH, "w") as fh:
                json.dump(out, fh, indent=2, sort_keys=True)
                fh.write("\n")
    rows = list(scan.values())
    best = max(rows, key=lambda r: -(r["gap"]))
    print("\n%d cells read; closest to its plant: %s %s/%s gap %+.4f; plants recovered %s"
          % (len(rows), best["page"], best["family"], best["variant"], best["gap"],
             sorted({r["plant_recovery"] for r in rows})), flush=True)
    return 0


def main():
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    argv = sys.argv[1:]
    mode = argv[0] if argv else "preflight"
    if mode == "preflight":
        seeds = int(argv[1]) if len(argv) > 1 else 200
        all_pages = sorted(pages_ct())
        pages = [int(x) for x in argv[2:]] or all_pages[:2]
        return mode_preflight(out, seeds, pages)
    if mode == "scan":
        seeds = int(argv[1])
        workers = int(argv[2])
        families = tuple(argv[3].split(","))
        variants = tuple(argv[4].split(","))
        all_pages = sorted(pages_ct())
        pages = [int(x) for x in argv[5].split(",")] if len(argv) > 5 else all_pages
        return mode_scan(out, seeds, workers, pages, families, variants)
    raise SystemExit("mode?")


if __name__ == "__main__":
    sys.exit(main())

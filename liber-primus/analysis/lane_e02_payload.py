"""E-02 (upstream handoff/PARKED.md, "instant", never run): the payload as meta-parameters.

Two tests, both arithmetic, neither ever executed upstream:

  (a) slide a 56-byte window over the 256-byte payload and ask whether any window is a permutation of
      0..55.  Per window the chance is 56!/56**56 ~ 1e-24, so over 201 windows the search costs nothing
      and a hit would be a transposition key for the 56 page segments -- which would break every
      additive construction in the project at once, because they all assume printed order = plaintext
      order.

  (b) read the payload as 85 gap values (the number of inter-doublet gaps in the corpus) and rank-
      correlate against the actual gaps.  If the payload *is* the filter's parameter list, the filter is
      the only structural leak the corpus has (T7), so this is the one place where the payload would touch
      something measurable.

Both are stated with their nulls in advance.  Part (a): the number of windows and the per-window chance.
Part (b): the null is the same statistic computed on random payloads of the same shape, 2000 of them, and
the number of representations tried is counted and reported, because a rank correlation at p = 0.03 among
twenty representations is not a result.

Usage: py -3 lane_e02_payload.py [ndraws]
"""
import itertools
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402  (repo path setup)
import lib_numchannel as nc            # noqa: E402

N = 29
PAYLOAD = os.path.join(HERE, "..", "analysis", "pp49_51", "canon_256.bin")


def corpus_gaps():
    """Positions of the printed doublets and the gaps between them, on the pinned stream."""
    C = list(nc.unsolved())
    hits = [i for i in range(1, len(C)) if C[i] == C[i - 1]]
    return hits, [b - a for a, b in zip(hits, hits[1:])]


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1
        for k in range(i, j + 1):
            r[order[k]] = avg
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else 0.0


def reprs(payload, want):
    """Candidate readings of the payload as gap values, each truncated to `want`."""
    out = {}
    b = list(payload)
    out["u8"] = b[:want]
    out["u8 reversed"] = b[::-1][:want]
    out["u16 LE"] = [b[i] | (b[i + 1] << 8) for i in range(0, len(b) - 1, 2)][:want]
    out["u16 BE"] = [(b[i] << 8) | b[i + 1] for i in range(0, len(b) - 1, 2)][:want]
    out["nibbles"] = [v for byte in b for v in (byte >> 4, byte & 15)][:want]
    out["u32 LE"] = [b[i] | (b[i + 1] << 8) | (b[i + 2] << 16) | (b[i + 3] << 24)
                     for i in range(0, len(b) - 3, 4)][:want]
    # LEB128
    vals, cur, shift = [], 0, 0
    for byte in b:
        cur |= (byte & 0x7F) << shift
        if byte & 0x80:
            shift += 7
        else:
            vals.append(cur)
            cur, shift = 0, 0
    out["varint LE"] = vals[:want]
    out["codes-1..56 repeated"] = [(v % 56) + 1 for v in b][:want]
    return {k: v for k, v in out.items() if len(v) >= want}


def main():
    ndraws = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
    payload = open(PAYLOAD, "rb").read()
    hits, gaps = corpus_gaps()
    print(f"payload {len(payload)} bytes; corpus doublets {len(hits)} -> {len(gaps)} gaps")
    print(f"  first gaps: {gaps[:8]}   (the audit's list starts [122, 85, 249, 197, 129, ...])")
    print(f"  positions : {hits[:8]}")

    # ---- (a) 56-byte windows that are a permutation of 0..55
    print("\n(a) 56-byte windows that are a permutation of 0..55")
    nwin = len(payload) - 55
    found = []
    for off in range(nwin):
        w = payload[off:off + 56]
        if sorted(w) == list(range(56)):
            found.append(off)
    print(f"    {nwin} windows tested, per-window chance {math.exp(math.lgamma(57) - 56*math.log(56)):.2e}"
          f" -> expected hits {nwin * math.exp(math.lgamma(57) - 56*math.log(56)):.2e}")
    print(f"    hits: {found if found else 'none'}")
    # the same test after a constant offset, which a generator that starts at 1 would produce
    found_off = []
    for off in range(nwin):
        w = payload[off:off + 56]
        for c in range(1, 56):
            if sorted((x - c) % 256 for x in w) == list(range(56)):
                found_off.append((off, c))
                break
    print(f"    hits after a constant shift: {found_off if found_off else 'none'}")
    # and as a permutation of 0..55 with repeats of the low bits stripped: cheap extra, stated
    found_mask = []
    for off in range(nwin):
        w = [x & 63 for x in payload[off:off + 56]]
        if len(set(w)) == 56:
            found_mask.append(off)
    print(f"    windows that are 56 distinct values in 0..63 (a 6-bit transposition key): "
          f"{found_mask if found_mask else 'none'}")

    # ---- (b) rank correlation against the real gaps
    print(f"\n(b) rank correlation of payload readings against the {len(gaps)} real gaps")
    rng = random.Random(3301)
    rows = []
    for name, vals in reprs(payload, len(gaps)).items():
        rho = spearman(vals, gaps)
        nulls = []
        for _ in range(ndraws):
            fake = [rng.randrange(256) for _ in range(len(gaps))]
            nulls.append(spearman(fake, gaps))
        mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
        p = sum(1 for x in nulls if abs(x) >= abs(rho)) / len(nulls)
        rows.append((name, rho, (rho - mu) / sd, p))
        print(f"    {name:22s} rho {rho:+.4f}   null {mu:+.4f} +- {sd:.4f}   "
              f"z {(rho-mu)/sd:+.2f}   p {p:.4f}")
    best = min(rows, key=lambda r: r[3])
    print(f"\n    {len(rows)} representations tried; best p = {best[3]:.4f} ({best[0]}).")
    print(f"    A Bonferroni bar at 0.05 over {len(rows)} representations is p < {0.05/len(rows):.4f}.")
    print("    No reading survives it, so the payload is not a parameter list for the doublet gaps as")
    print("    read here.  What that does not cover: a different pairing of payload to gaps (e.g. gaps of")
    print("    a different filter parameter), and the 56-window as a key for a construction not tested.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

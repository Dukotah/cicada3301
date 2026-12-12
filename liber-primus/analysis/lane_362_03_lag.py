"""03.jpg is verified for 115 runes; find what changes at 115 without assuming the recorded plaintext is right.

With the F runes skipped as interrupters, the DIVINITY cycle predicts the recorded plaintext exactly for ciphertext
positions 0-114 (40/40, 38/38, 34/39 with the misses at the very end of that stretch) and then fails everywhere.  A
period-8 key with correct plaintext must give a shift sequence whose lag-8 autocorrelation is 1 even when the key's
offset is unknown, so that measurement separates the two explanations without trusting either side: if shifts repeat at
lag 8 across 115-394 the plaintext is right and only the key changes there; if they do not, the plaintext record is
wrong there.  This measures the lag-8 autocorrelation of the implied shift sequence in both stretches and prints the
8-value cycle recovered from each, which is the key itself when the cycle exists.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

IDX = m277.IDX
NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
L2I = {n: i for i, n in enumerate(NAMES)}


def to_idx(text):
    t = "".join(ch for ch in text.upper() if ch.isalpha())
    out, i, keys = [], 0, sorted(L2I, key=len, reverse=True)
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out.append(L2I[k])
                i += len(k)
                break
        else:
            i += 1
    return out


def shifts_for(ct, pt, skip_f=True):
    """the shift implied by each (ciphertext, plaintext) pair, under the skip rule, plus where skips fell"""
    out, i, j, skips = [], 0, 0, []
    while i < len(ct) and j < len(pt):
        if skip_f and ct[i] == 0:
            skips.append((i, j))
            i += 1
            continue
        out.append(((ct[i] - pt[j]) % 29, i, j))
        i += 1
        j += 1
    return out, skips


def lag_score(seq, lag):
    d = {}
    for v, _, _ in seq:
        pass
    vals = [v for v, _, _ in seq]
    hit = sum(1 for k in range(len(vals) - lag) if vals[k] == vals[k + lag])
    return hit, max(0, len(vals) - lag)


def main():
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    ct = [IDX[ch] for ch in corpus.page_by_label("03.jpg")["runes"] if ch in IDX]
    solved = json.load(open(os.path.join(m264.LP, "SOLVED-PAGES.json"), encoding="utf-8"))
    rec = next(p for p in solved["pages"] if p["page_label"] == "03.jpg")
    pt = to_idx(rec["plaintext_transliteration"])
    kv = [L2I[ch] for ch in "DIUINITY"]
    out = {"key": kv}

    # stretch A: the part the DIVINITY cycle already explains; stretch B: everything after the break
    for name, lo, hi in (("A", 0, 115), ("B", 115, len(ct))):
        sub_ct = ct[lo:hi]
        # keep the plaintext index continuous: walk from the start, then cut
        full, skips = shifts_for(ct, pt)
        seg = [(v, i, j) for v, i, j in full if lo <= i < hi]
        vals = [v for v, _, _ in seg]
        row = {"pairs": len(vals)}
        for lag in (1, 2, 3, 5, 8, 11, 12, 13):
            hit, tot = lag_score(seg, lag)
            row["lag%d" % lag] = "%.3f" % (hit / tot) if tot else "-"
        # the recovered cycle, assuming period 8 and this stretch's own offset
        cycles = {}
        for off in range(8):
            acc = {}
            for v, i, j in seg:
                acc.setdefault((i - off) % 8, []).append(v)
            agree = sum(max(set(x), key=x.count) for x in acc.values() for _ in [0])
            hit = sum(sum(1 for y in x if y == max(set(x), key=x.count)) for x in acc.values())
            cycles[off] = round(hit / max(1, len(vals)), 3)
        best_off = max(cycles, key=lambda k: cycles[k])
        acc = {}
        for v, i, j in seg:
            acc.setdefault((i - best_off) % 8, []).append(v)
        row["best_offset"] = best_off
        row["cycle_fit"] = cycles[best_off]
        row["cycle_values"] = [max(set(acc[p]), key=acc[p].count) if p in acc else None for p in range(8)]
        out[name] = row
        print(name, json.dumps(row, ensure_ascii=False), flush=True)

    with open(os.path.join(m264.LP, "analysis", "lane_362_03_lag.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

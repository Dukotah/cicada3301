"""Lane 289: blind Vigenere key search with escape-aware decoding (hill climbing).

Lane 288 showed the textbook attack is dead in this book: the per-column estimate
assumes a rigid key, and one plaintext F (written literally, consuming no key step,
K-COR-38/K-COR-46) shifts the phase for the whole rest of the page.  Its column
estimates were phase garbage even on the koan page, whose key and plaintext we know.

So the key has to be searched against a decoder that is allowed to skip.  This lane
scores a candidate key by walking the page and choosing, at every position, between
the normal step (p = c - key[j]) and the escape step (p = F, j unchanged), taking the
better bigram; then it climbs: for every slot of the key, try all 29 runes, keep the
best, sweep until nothing improves.

Controls, both required before any negative on LP2 counts:
  * master page 13 (key FIRFUMFERENFE, 13 slots) must be recovered blind from a
    flat start, reaching about -2.75;
  * a shuffled version of the same page must NOT be recovered.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402

TXT = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X",
       "S", "T", "B", "E", "M", "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
CLEARTEXT_PAGES = [4, 9, 10, 11, 12, 15, 73]


def render(seq):
    return "".join(TXT[x] for x in seq)


def ref_unigrams():
    pages = m277.parse_master()
    IDX = m277.IDX
    seq = []
    for pi in CLEARTEXT_PAGES:
        seq += [IDX[ch] for ch in pages[pi - 1]]
    counts = np.bincount(np.array(seq, dtype=np.int32), minlength=29) + 0.5
    return np.log(counts / counts.sum())


def greedy_decode(c, key, LOG):
    """one path, escape allowed only where c is a literal F; returns score, path"""
    cl = [int(x) for x in c]
    L = len(key)
    j, prev, tot = 0, 0, 0.0
    path = []
    for cv in cl:
        p = (cv - key[j]) % 29
        best = (LOG[prev, p], p, 1)
        if cv == 0:
            alt = (LOG[prev, 0], 0, 0)
            if alt[0] > best[0]:
                best = alt
        tot += best[0]
        prev = best[1]
        j = (j + best[2]) % L
        path.append(prev)
    return tot / max(1, len(cl) - 1), path


def dp_decode(c, key, LOG, beam=6):
    states = {(0, 0): (0.0, [])}
    for cv in c:
        new = {}
        for (kp, prev), (sc, path) in states.items():
            p = (int(cv) - key[kp % len(key)]) % 29
            ns = sc + LOG[prev, p]
            k2 = ((kp + 1) % len(key), p)
            if k2 not in new or new[k2][0] < ns:
                new[k2] = (ns, path + [p])
            if cv == 0:
                ns2 = sc + LOG[prev, 0]
                k3 = (kp, 0)
                if k3 not in new or new[k3][0] < ns2:
                    new[k3] = (ns2, path + [0])
        by = {}
        for (kp, prev), v in new.items():
            by.setdefault(kp, []).append((v[0], prev, v[1]))
        states = {}
        for kp, lst in by.items():
            lst.sort(key=lambda t: -t[0])
            for sc, prev, path in lst[:beam]:
                states[(kp, prev)] = (sc, path)
    sc, path = max(states.values(), key=lambda v: v[0])
    return sc / (len(c) - 1), path


def climb(c, L, LOG, sweeps=8):
    key = [0] * L
    best = greedy_decode(c, key, LOG)[0]
    for _ in range(sweeps):
        improved = False
        for j in range(L):
            cur = key[j]
            for v in range(29):
                if v == cur:
                    continue
                key[j] = v
                s = greedy_decode(c, key, LOG)[0]
                if s > best + 1e-9:
                    best, cur, improved = s, v, True
            key[j] = cur
        if not improved:
            break
    return key, best


def colinit(c, L, UNI, LOG):
    key = []
    for k in range(L):
        col = c[k::L]
        bv, bs = 0, -1e18
        for v in range(29):
            s = float(UNI[(col - v) % 29].sum())
            if s > bs:
                bs, bv = s, v
        key.append(bv)
    return key


def climb_from(c, key, LOG, sweeps=8):
    best = greedy_decode(c, key, LOG)[0]
    key = list(key)
    for _ in range(sweeps):
        improved = False
        for j in range(len(key)):
            cur = key[j]
            for v in range(29):
                if v == cur:
                    continue
                key[j] = v
                s = greedy_decode(c, key, LOG)[0]
                if s > best + 1e-9:
                    best, cur, improved = s, v, True
            key[j] = cur
        if not improved:
            break
    return key, best


def attack(c, LOG, UNI, Ls):
    rows = []
    for L in Ls:
        seeds = [("flat", [0] * L), ("column", colinit(c, L, UNI, LOG))]
        for name, seed in seeds:
            key, s = climb_from(c, seed, LOG)
            sdp, path = dp_decode(c, key, LOG)
            rows.append({"L": L, "seed": name, "key": key,
                         "greedy": round(s, 4), "dp": round(sdp, 4),
                         "text": render(path[:70])})
    rows.sort(key=lambda r: -r["dp"])
    return rows


def control(LOG, UNI):
    pages = m277.parse_master()
    IDX = m277.IDX
    c = np.array([IDX[ch] for ch in pages[12]], dtype=np.int32)
    key_true = m285.to_idx("FIRFUMFERENFE")
    s_true, path_true = dp_decode(c, key_true, LOG)
    rows = attack(c, LOG, UNI, range(1, 21))
    best13 = max([r for r in rows if r["L"] == 13], key=lambda r: r["dp"])
    rng = np.random.RandomState(3301)
    perm = rng.permutation(len(c))
    cshuf = c[perm]
    rows_shuf = attack(cshuf, LOG, UNI, range(1, 21))
    return {
        "runes": int(len(c)),
        "true_key": key_true,
        "true_dp": round(s_true, 4),
        "true_text": render(path_true[:70]),
        "best_L13": best13,
        "recovered_true_key": best13["key"] == key_true,
        "best_overall": rows[0],
        "shuffled_best": rows_shuf[0],
        "shuffled_best_L13": max([r for r in rows_shuf if r["L"] == 13],
                                 key=lambda r: r["dp"]),
    }


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    UNI = ref_unigrams()
    ctl = control(LOG, UNI)
    print(json.dumps(ctl, ensure_ascii=False, indent=1))
    out = {"control": ctl}
    with open(os.path.join(m264.LP, "analysis", "lane_289_key_search.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

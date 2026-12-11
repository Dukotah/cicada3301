"""Lane 288: recover an unknown Vigenere key from the unsolved pages, with F-skip.

Lane 286 verified the book's Vigenere convention on its own worked example (the koan
page decodes at -2.739): c = p + v(key rune) mod 29, and a plaintext F is written as
F without consuming a key step.  Every attack so far in this project that assumed a
rigid key would have been destroyed by that escape, because one escape shifts the
key phase for the whole rest of the page.

This lane therefore attacks the pages for real:

  1. reference English distribution taken from the book's own cleartext pages
     (master 4, 9, 10, 11, 12, 15, 73), so no outside corpus is involved;
  2. for each key length L = 1..20 the key is estimated column by column with those
     log frequencies, the page is decoded and the bigram score recorded;
  3. the best few (L, key) are refined with the escape-aware DP: decode, read the
     shift actually used at every position off the path, re-estimate the key, repeat.

Control: the same solver, run blind on master pages 13 and 14, must reach the known
plaintext; otherwise the search itself is broken and a negative on LP2 means nothing.
A page is solved only if it reaches the cleartext level, about -2.75 to -3.0.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402
import lane_285_vigenere_check as m285  # noqa: E402

FILES = ["relikd_p15-22.txt", "relikd_p23-26.txt", "relikd_p27-32.txt",
         "relikd_p33-39.txt", "relikd_p40-53.txt", "relikd_p54-55.txt"]
CLEARTEXT_PAGES = [4, 9, 10, 11, 12, 15, 73]
MAXL = 20
SOLVED = -3.05
TXT = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X",
       "S", "T", "B", "E", "M", "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]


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


def score(seq, LOG):
    a = np.asarray(seq, dtype=np.int32)
    return float(LOG[a[:-1], a[1:]].mean())


def decode_skip(c, key, LOG, beam=5):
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


def estimate_keys(c, UNI):
    out = []
    for L in range(1, MAXL + 1):
        key = []
        for k in range(L):
            col = c[k::L]
            best_v, best_s = 0, -1e18
            for v in range(29):
                s = float(UNI[(col - v) % 29].sum())
                if s > best_s:
                    best_s, best_v = s, v
            key.append(best_v)
        out.append({"L": L, "key": key})
    return out


def refine(c, key, LOG):
    s = None
    for _ in range(4):
        s, path = decode_skip(c, key, LOG)
        slots = [dict() for _ in range(len(key))]
        kp = 0
        for i in range(len(c)):
            if c[i] == 0 and path[i] == 0:
                continue
            sh = (int(c[i]) - path[i]) % 29
            slots[kp % len(key)][sh] = slots[kp % len(key)].get(sh, 0) + 1
            kp += 1
        newkey = [max(d.items(), key=lambda kv: kv[1])[0] if d else key[j]
                  for j, d in enumerate(slots)]
        if newkey == key:
            break
        key = newkey
    return key, s, path


def control(LOG, UNI):
    """Known answer: master pages 13 and 14 are the koan, key FIRFUMFERENFE, len 13."""
    pages = m277.parse_master()
    IDX = m277.IDX
    key_true = m285.to_idx("FIRFUMFERENFE")
    res = {}
    for pi in (13, 14):
        c = np.array([IDX[ch] for ch in pages[pi - 1]], dtype=np.int32)
        s_true, path = decode_skip(c, key_true, LOG)
        res[pi] = {"runes": int(len(c)),
                   "true_key": key_true,
                   "true_key_score_skip": round(s_true, 4),
                   "true_plaintext": render(path[:70]),
                   "estimates": {}}
        best = None
        for cand in estimate_keys(c, UNI):
            key2, s2, path2 = refine(c, cand["key"], LOG)
            row = {"L": len(key2), "key": key2, "score": round(s2, 4),
                   "text": render(path2[:70])}
            res[pi]["estimates"][cand["L"]] = row
            if best is None or s2 > best["score"]:
                best = row
        res[pi]["best"] = best
        res[pi]["blind_recovery_ok"] = bool(
            best["L"] in (13, 1) and best["score"] > s_true - 0.05)
        res[pi]["blind_text_matches"] = bool(best["text"] == render(path[:70]))
    return res


def main():
    TAB = m264.bigram_table()
    LOG = TAB.reshape(29, 29).astype(np.float64)
    UNI = ref_unigrams()
    out = {"reference_pages": CLEARTEXT_PAGES, "max_key_len": MAXL,
           "solved_threshold": SOLVED, "control": control(LOG, UNI), "pages": {}}

    for f in FILES:
        c = np.array(m264.runes(os.path.join(m264.LP, "data", "sources", f)), dtype=np.int32)
        if len(c) < 60:
            continue
        rows = []
        for cand in estimate_keys(c, UNI):
            key2, s2, path2 = refine(c, cand["key"], LOG)
            rows.append({"L": len(key2), "key": key2, "score": round(s2, 4),
                         "text": render(path2[:70])})
        rows.sort(key=lambda r: -r["score"])
        out["pages"][f] = {"runes": int(len(c)), "top": rows[:5],
                           "solved": bool(rows[0]["score"] > SOLVED)}
    solved = [f for f, r in out["pages"].items() if r["solved"]]
    out["solved_pages"] = solved
    print(json.dumps(out, ensure_ascii=False, indent=1)[:6000])
    with open(os.path.join(m264.LP, "analysis", "lane_288_key_recovery.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

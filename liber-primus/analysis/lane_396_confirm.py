"""Lane 396: confirm the sweeps' best keys over the whole page instead of a hundred-rune prefix.

Every ladder so far reports the best key per page from a hundred-rune prefix scored at a fixed phase, and it drops the
survivors' pool when it writes its JSON - one key per page.  So the only question left for a finished sweep is whether the
winning key, read over the whole page with the phase allowed to move (K-INST-33), gives text a dictionary can read.  A key
that is really the page's will hold up; a prefix artefact will not.

Run: python3 analysis/lane_396_confirm.py [--glob lane_340_six_keys_shard*.json] [--top 12]
"""
import argparse
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import qscreen  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402

N = 29
IDX = l384.IDX
W = 25


def rigid(ct, key, sign):
    k = np.asarray(key, dtype=np.int64)
    return (ct - k[np.arange(len(ct)) % len(k)]) % N if sign < 0 else (ct + k[np.arange(len(ct)) % len(k)]) % N


def phase_free(ct, key, sign, QLOG, window=W):
    """each window keeps whichever phase of the key reads best, then the windows are joined"""
    k = np.asarray(key, dtype=np.int64)
    L = len(k)
    out = np.empty(len(ct), dtype=np.int64)
    for start in range(0, len(ct), window):
        seg = ct[start:start + window]
        best, keep = -1e18, None
        for ph in range(L):
            tile = k[(ph + np.arange(len(seg))) % L]
            p = (seg - tile) % N if sign < 0 else (seg + tile) % N
            if len(p) >= 4:
                q = float(QLOG[p[:-3] * N ** 3 + p[1:-2] * N ** 2 + p[2:-1] * N + p[3:]].mean())
            else:
                q = 0.0
            if q > best:
                best, keep = q, p
        out[start:start + len(seg)] = keep
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--glob", default="lane_340_six_keys_shard*.json")
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--allow-bigram", action="store_true", help="also read the superseded bigram-stage backups")
    args = ap.parse_args()
    QLOG = qscreen.quad_table()
    pages = l384.m277.parse_master()
    lex = lexicon()
    rows = []
    for path in sorted(glob.glob(os.path.join(HERE, args.glob))):
        if path.endswith(".bigram.json") and not args.allow_bigram:
            continue
        d = json.load(open(path))
        for pageno, rec in d.get("pages", {}).items():
            n = int(pageno)
            key = rec["key"]
            ct = np.array([IDX[c] for c in pages[n - 1] if c in IDX], dtype=np.int64)
            best = {"cov": -1.0}
            for sign in (-1, 1):
                for name, pl in (("rigid", rigid(ct, key, sign)),
                                 ("phase-free", phase_free(ct, key, sign, QLOG))):
                    txt = l384.translit(pl)
                    ph = phrase_score(txt, lex)
                    if ph["covered"] > best["cov"]:
                        best = {"cov": float(ph["covered"]), "mode": name, "sign": sign, "text": txt,
                                "words": ph["words"], "phrase": ph["longest_phrase"]}
            rows.append({"page": n, "key": l384.translit(np.array(key)), "coverage": round(best["cov"], 3),
                         "mode": best.get("mode"), "sign": best.get("sign"), "words": best.get("words"),
                         "phrase": best.get("phrase"), "text": best.get("text", "")[:120],
                         "source": os.path.basename(path)})
    rows.sort(key=lambda r: -r["coverage"])
    for r in rows[:args.top]:
        print("page %2d  cov %.3f  %-10s sign %+d  words %2s  %-12s | %s"
              % (r["page"], r["coverage"], r["mode"], r["sign"], r["words"], r["key"], r["text"]), flush=True)
    print("pages covered: %d  max coverage %.3f  median %.3f"
          % (len(rows), rows[0]["coverage"] if rows else 0.0,
             float(np.median([r["coverage"] for r in rows])) if rows else 0.0), flush=True)
    json.dump(rows, open(os.path.join(HERE, "lane_396_confirm.json"), "w"), indent=1)


if __name__ == "__main__":
    main()

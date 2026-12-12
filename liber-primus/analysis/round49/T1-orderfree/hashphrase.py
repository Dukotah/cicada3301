"""R49-T1d: phrase-derived keystreams (hash of a Cicada phrase -> bytes -> runes) under the order-free recognizer.

Phrases: every contiguous 1..6-word span inside each line of the solved LP1/LP2 English reference
(round45/W1-spaces/inputs/lp1-plaintext-reference.txt), every line of round29/L1-onion3-crack/keys_big.txt, and the
AN END SHA-512 hex. Forms: as written (upper, spaced), no spaces, lower-case spaced.
Hashes: md5, sha1, sha256, sha512. Expanders to 600 bytes: CHAIN (h_{i+1} = H(h_i), raw digests concatenated) and
CTR (H(phrase || decimal i)). Reductions: byte % 29, (byte*29) >> 8, nibbles (hi, lo).
Decoded at offset 0 from the LP2 start, each section start and each page start, both signs, keyskip1, L=120.
B-04 / R40-B3 swept 2,165 + 534 Cicada seeds under ordered English / 12-register LMs; this is a ~5x larger phrase
set under a recognizer that is order- and alphabet-free.

    python hashphrase.py      -> sweep_hashphrase.json
"""
import hashlib
import json
import os
import re
import sys
import time

import numpy as np
from numba import njit, prange

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
import r49lib as L          # noqa: E402
import t1lib as T           # noqa: E402

N = 29
L1 = 120
NB = 600
TOPK = 60


def phrases():
    ref = open(os.path.join(L.LP, "analysis", "round45", "W1-spaces", "inputs", "lp1-plaintext-reference.txt"),
               encoding="utf-8").read()
    out = set()
    for line in ref.split("\n"):
        if line.startswith("#") or not line.strip():
            continue
        w = re.findall(r"[A-Z]+", line.upper())
        for n in range(1, 7):
            for i in range(len(w) - n + 1):
                out.add(" ".join(w[i:i + n]))
    kb = os.path.join(L.LP, "analysis", "round29", "L1-onion3-crack", "keys_big.txt")
    for line in open(kb, encoding="utf-8", errors="ignore"):
        if line.strip():
            out.add(line.strip())
    out.add(open(os.path.join(L.LP, "analysis", "armada20", "key_anend_hash.txt"), encoding="utf-8").read().strip())
    forms = set()
    for p in out:
        forms.add(p)
        forms.add(p.replace(" ", ""))
        forms.add(p.lower())
    return sorted(forms)


def expand(data, hname, mode):
    H = lambda b: hashlib.new(hname, b).digest()
    buf = b""
    if mode == "chain":
        h = H(data)
        while len(buf) < NB:
            buf += h
            h = H(h)
    else:
        i = 0
        while len(buf) < NB:
            buf += H(data + str(i).encode())
            i += 1
    return np.frombuffer(buf[:NB], dtype=np.uint8).astype(np.int64)


def reduce(b, red):
    if red == "mod":
        return b % N
    if red == "scale":
        return (b * N) >> 8
    nib = np.empty(2 * len(b), np.int64)
    nib[0::2] = b >> 4
    nib[1::2] = b & 15
    return nib


@njit(parallel=True, cache=True)
def sweep_keys(ct, keys, s, L, W, logf, out):
    for k in prange(keys.shape[0]):
        out[k] = T.decode_ioc(ct, keys[k], 0, s, L, W, logf)[0]


def main():
    C = L.corpora()
    logf = np.log(np.mean([L.unigram(C[r][0]) for r in L.REGISTERS if len(C[r][0]) > 5000], axis=0))
    S = L.lp2_structure()
    ct = S["ct"]
    starts = sorted(set(S["page_starts"]) | set(S["sect_starts"]))
    P = phrases()
    print("phrases (all forms):", len(P), flush=True)
    bins = np.linspace(0.5, 3.0, 251)
    res = dict(L=L1, n_phrases=len(P), starts=starts, bins=bins.tolist(), cells=[])
    t0 = time.time()
    for hname in ("md5", "sha1", "sha256", "sha512"):
        for mode in ("chain", "ctr"):
            raw = [expand(p.encode("utf-8"), hname, mode) for p in P]
            for red in ("mod", "scale", "nib"):
                K = np.ascontiguousarray(np.stack([reduce(b, red)[:NB] for b in raw]))
                h = np.zeros(250, np.int64)
                best = []
                v = np.zeros(len(K))
                for st in starts:
                    c = np.ascontiguousarray(ct[st:st + L1])
                    for s in (-1, 1):
                        sweep_keys(c, K, s, L1, 8, logf, v)
                        h += np.histogram(v, bins)[0]
                        top = np.argpartition(-v, 20)[:20]
                        best.extend((float(v[t]), int(st), int(s), P[t]) for t in top)
                best.sort(reverse=True)
                cell = dict(hash=hname, expander=mode, reduction=red, n_decodes=len(K) * len(starts) * 2,
                            hist=h.tolist(), top=best[:TOPK])
                res["cells"].append(cell)
                json.dump(res, open(os.path.join(HERE, "sweep_hashphrase.json"), "w"))
                print(hname, mode, red, "max", round(best[0][0], 3), best[0][1:3], repr(best[0][3][:40]),
                      round(time.time() - t0), "s", flush=True)
            del raw


if __name__ == "__main__":
    main()

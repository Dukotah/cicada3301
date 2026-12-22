"""R50-L4 prep: LP2 ciphertext + starts, English/Latin trigram LMs, OEIS keystreams (mod 29, deduplicated).

    python prep.py            # writes data/*.bin (gitignored) + data/meta.json

LMs: interpolated trigram (0.6 tri + 0.3 bi + 0.1 uni, add-0.1) on the TRAIN halves of the standing corpora
(r49lib.corpora): ENG = EN_MODERN + EN_KJV + LP1_REAL, LAT = LATIN. Held-out halves are reserved for plants.
OEIS: every stripped entry with >= MINT terms; first KMAX terms reduced mod 29; exact-duplicate residue vectors merged
(the A-numbers of each unique vector are kept in data/oeis_ids.json).
"""
import gzip
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "round49"))
import r49lib as L  # noqa: E402

N = 29
MINT = 20
KMAX = 200
D = os.path.join(HERE, "data")


def trigram_lm(a):
    a = np.asarray(a, np.int64)
    u = np.bincount(a, minlength=N) + 0.1
    u = u / u.sum()
    b = np.zeros((N, N)) + 0.1
    np.add.at(b, (a[:-1], a[1:]), 1)
    b = b / b.sum(1, keepdims=True)
    t = np.zeros((N, N, N)) + 0.1
    np.add.at(t, (a[:-2], a[1:-1], a[2:]), 1)
    t = t / t.sum(2, keepdims=True)
    tri = np.log(0.6 * t + 0.3 * b[None, :, :] + 0.1 * u[None, None, :])
    bi = np.log(0.75 * b + 0.25 * u[None, :])
    return np.concatenate([tri.ravel(), bi.ravel(), np.log(u)]).astype(np.float32)


def corpora_split():
    cache = os.path.join(D, "corp.npz")
    if os.path.exists(cache):
        z = np.load(cache)
        return {k: z[k] for k in z.files}
    C = L.corpora()
    out = {}
    for r in ("EN_MODERN", "EN_KJV", "LP1_REAL", "LATIN"):
        out[r + "_tr"] = C[r][0].astype(np.int8)
        out[r + "_ho"] = C[r][1].astype(np.int8)
    np.savez_compressed(cache, **out)
    return out


def oeis():
    path = os.path.join(HERE, "stripped.gz")
    seen = {}
    ids = []
    lens = []
    nent = nkept = 0
    with gzip.open(path, "rt") as f:
        for line in f:
            if not line.startswith("A"):
                continue
            nent += 1
            aid, _, rest = line.partition(" ")
            terms = [t for t in rest.strip().strip(",").split(",") if t]
            if len(terms) < MINT:
                continue
            nkept += 1
            r = bytes(int(t) % N for t in terms[:KMAX])
            if r in seen:
                ids[seen[r]].append(aid)
            else:
                seen[r] = len(ids)
                ids.append([aid])
                lens.append(len(r))
    keys = list(seen.keys())
    off = np.zeros(len(keys) + 1, np.int64)
    off[1:] = np.cumsum([len(k) for k in keys])
    blob = np.frombuffer(b"".join(keys), np.int8)
    return blob, off, ids, nent, nkept


def main():
    os.makedirs(D, exist_ok=True)
    S = L.lp2_structure()
    ct = S["ct"].astype(np.int8)
    starts = sorted(set(S["page_starts"]) | set(S["sect_starts"]) | set(S["para_starts"]))
    ct.tofile(os.path.join(D, "ct.bin"))
    np.array(starts, np.int32).tofile(os.path.join(D, "starts.bin"))
    C = corpora_split()
    eng = np.concatenate([C["EN_MODERN_tr"], C["EN_KJV_tr"], C["LP1_REAL_tr"]]).astype(np.int64)
    lat = C["LATIN_tr"].astype(np.int64)
    np.concatenate([trigram_lm(eng), trigram_lm(lat)]).tofile(os.path.join(D, "lm.bin"))
    blob, off, ids, nent, nkept = oeis()
    blob.tofile(os.path.join(D, "oeis_keys.bin"))
    off.tofile(os.path.join(D, "oeis_off.bin"))
    json.dump(ids, open(os.path.join(D, "oeis_ids.json"), "w"))
    lens = np.diff(off)
    meta = dict(n_ct=int(len(ct)), starts=starts, n_starts=len(starts), sect_starts=S["sect_starts"],
                para_starts=S["para_starts"], page_starts=S["page_starts"], oeis_entries=nent,
                oeis_ge_minterms=nkept, oeis_unique_keys=int(len(ids)), min_terms=MINT, kmax=KMAX,
                len_quantiles={q: int(np.quantile(lens, q)) for q in (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0)})
    json.dump(meta, open(os.path.join(D, "meta.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in meta.items() if "starts" not in k}, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Pack C24 Tier 2 (java.util.Random, crib-free) LLL SoA tables, cross-book 12-grams, and ciphertext.

Usage:
    python challenges/examples/c24_tier2_pack.py --out-dir c24_t2_pack [--top-k 2000]
"""
import argparse
import collections
import glob
import json
import os
import sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(REPO / "challenges" / "c24"))
sys.path.insert(0, str(HERE))
import tierlib as T  # noqa: E402
import c24_tier1_attack as A  # noqa: E402

N_DIM = 12
L_COUNT = 1 << 17
M31 = 1 << 31


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default="c24_t2_pack")
    ap.add_argument("--cipher", default=str(REPO / "challenges" / "c24" / "tier2.txt"))
    ap.add_argument("--top-k", type=int, default=2000)
    a = ap.parse_args()

    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    print("1) Building LLL lattice (n=12)...", flush=True)
    s = A.Solver(N_DIM)
    T0 = ((M31 // 58) - (s.g.astype(np.int64) * A.U29) % M31) % M31
    BC = (T0.astype(np.float64) @ s.Rinv).astype(np.float32)

    T0.T.astype(np.uint32).tofile(out / "t0_soa.u32")
    BC.T.astype(np.float32).tofile(out / "bc_soa.f32")

    u29k = np.array([(k * A.U29) % M31 for k in range(29)], dtype=np.uint32)
    m31_rinv = (float(M31) * s.Rinv).astype(np.float32)
    ri_mod31 = (s.Ri % M31).astype(np.uint32)
    meta = {
        "n_dim": N_DIM,
        "inv0": int(s.inv0),
        "u29k": u29k.tolist(),
        "rinv": s.Rinv.astype(np.float32).tolist(),
        "m31_rinv": m31_rinv.tolist(),
        "ri_mod31": ri_mod31.tolist(),
    }
    (out / "t2_meta.json").write_text(json.dumps(meta), encoding="utf-8")

    C = T.runes_of(Path(a.cipher).read_text(encoding="utf-8"))
    np.array(C, dtype=np.uint8).tofile(out / "tier2_ct.u8")
    (out / "c24_tier2_gpu.cu").write_bytes((HERE / "c24_tier2_gpu.cu").read_bytes())

    print("2) Building cross-book 12-gram lexicon...", flush=True)
    paths = (
        sorted(glob.glob(str(REPO / "liber-primus" / "data" / "keys" / "armada18" / "*.txt")))
        + sorted(glob.glob(str(REPO / "liber-primus" / "data" / "keys" / "armada19" / "*.txt")))
    )
    skip_kw = ("777", "book_of_lies", "doctrine", "magna_carta", "dante", "homer", "ovid",
               "bhagavad", "agrippa", "psalms", "revelation", "mabinogion", "kjb_", "shakespeare")
    df = collections.Counter()
    tf = collections.Counter()
    n_books = 0
    for p in paths:
        bn = os.path.basename(p).lower()
        if any(k in bn for k in skip_kw):
            continue
        sz = os.path.getsize(p)
        if sz < 100_000 or sz > 2_000_000:
            continue
        raw = open(p, encoding="utf-8", errors="ignore").read()
        raw = raw[len(raw) // 10 : len(raw) * 85 // 100]
        stream = [r for sent in T.text_sentences(raw) for w in sent for r in w]
        if len(stream) < 50_000:
            continue
        n_books += 1
        seen = collections.Counter()
        for i in range(len(stream) - N_DIM):
            seen[tuple(stream[i : i + N_DIM])] += 1
        for g, c in seen.items():
            df[g] += 1
            tf[g] += min(c, 10)

    ranked = sorted([g for g, d in df.items() if d >= 3], key=lambda g: (-df[g], -tf[g]))
    cribs = np.array(ranked[: min(a.top_k, len(ranked))], dtype=np.uint8)
    cribs.tofile(out / "cribs.u8")
    print(f"Packed {len(C)} runes, {cribs.shape[0]} cribs from {n_books} books -> {out}")


if __name__ == "__main__":
    main()

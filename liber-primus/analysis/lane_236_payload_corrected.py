#!/usr/bin/env python3
"""Lane 236 -- re-running the payload-as-key test with the three bytes the code pages correct.

Campaign XVIII tested `canon_256.bin` as a skip-aware keystream and found nothing: 4 variants x
2 signs x 2 atbash x 55 pages, best -6.756 against a noise maximum of -6.82, zero hits. Lane 235
then showed that the code pages carry the same blob with **three** bytes read differently, all of
them the case-ambiguous glyph pairs `1l`, `0l`, `3I` where the OutGuess extraction has `L`, `L`,
`i`. Three bytes out of 256 change three key symbols out of 256, which is unlikely to matter --
but "unlikely" is not a measurement, and the corrected reading is the one the book itself
supplies, so the test is re-run on it.

What is measured: the same instrument (Campaign XVIII's skip-aware beam, which is the only
sound one under the 0.807 filter), the same 55 pages, both signs and both atbash states, for the
corrected payload against the old canonical one. If the three bytes are worth nothing, the two
best scores land within noise of each other and both below the confirm bar; if the corrected
reading unlocks a page, one beats the other by an amount no key-difference of three symbols
could explain.

The period-256 whole-corpus reading is included but at a reduced beam width, and the reduction is
stated, because the point of this lane is the byte correction and not a re-run of the full sweep.

Usage: python3 analysis/lane_236_payload_corrected.py
"""
from __future__ import annotations

import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(LP, "src"))
sys.path.insert(0, os.path.join(HERE, "campaign18_skip"))

import lp.gematria as gp  # noqa: E402
from lp import score as sc  # noqa: E402
from skipdecode import idx_to_trans  # noqa: E402
from run_stats import load_pages  # noqa: E402
import sweep as SW  # noqa: E402

N = gp.N
Q = sc.default()
CONF, NULLMAX = -5.5, -6.82
MD = os.path.join(LP, "data", "scream314_lp.md")
ALPHABET = "0123456789" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + "abcdefghijklmnopqrstuvwx"
IDX = {c: i for i, c in enumerate(ALPHABET)}
CELL = re.compile(r"^[0-4][0-9A-Za-z]$")


def code_payload():
    lines = open(MD, encoding="utf-8").read().splitlines()
    cur, mode, cells = None, None, []
    for ln in lines:
        m = re.match(r"^## (.+)$", ln)
        if m:
            cur, mode = m.group(1).strip(), None
            continue
        s = ln.strip()
        if s.startswith("base60"):
            mode = "b60"
            continue
        if s.startswith("dec"):
            mode = None
            continue
        if cur is None or mode != "b60":
            continue
        toks = s.split()
        if len(toks) == 8 and all(CELL.match(t) for t in toks):
            cells.extend(toks)
    return np.asarray([60 * int(c[0]) + IDX[c[1]] for c in cells], dtype=np.int64)


def canon():
    p = os.path.join(HERE, "pp49_51", "canon_256.bin")
    return np.frombuffer(open(p, "rb").read(), dtype=np.uint8).astype(np.int64)


def sweep_page(ct, ks, sign, atb):
    ct2 = ((N - 1) - ct) % N if atb else ct
    Ln = len(ct2)
    K = np.concatenate([ks] * (Ln // len(ks) + 2))[:Ln]
    return SW.beam(ct2, K, sign, 0, Ln, 320)


def main():
    cp, cn = code_payload(), canon()
    diff = np.nonzero(cp != cn)[0]
    print("corrected payload differs from canon at offsets %s (%d bytes)"
          % (diff.tolist(), diff.size))
    variants = {"code-pages": cp, "canon": cn}
    pages = load_pages()[:-2]
    print("pages %d" % len(pages))

    results = {}
    for name, pay in variants.items():
        ks = pay % N
        best = (-99.0, None)
        for sign in (-1, 1):
            for atb in (0, 1):
                for pn, pg in enumerate(pages):
                    ct = np.asarray(pg, dtype=np.int64)
                    pi = sweep_page(ct, ks, sign, atb)
                    s = Q.score_norm(idx_to_trans(pi))
                    if s > best[0]:
                        best = (s, (sign, atb, pn))
        results[name] = best
        print("%-12s best %+.3f via sign %+d atbash %d page %d"
              % (name, best[0], best[1][0], best[1][1], best[1][2]))

    print("\n== the corrected payload against the period-256 corpus reading (beam 64) ==")
    from lp import corpus
    whole = []
    for label in ("32.jpg - 15.jpg", "57.jpg - 40.jpg"):
        p = corpus.page_by_label(label)
        if p:
            whole.extend(gp.runes_to_indices("".join(c for c in p["runes"]
                                                     if c in set(gp.RUNES))))
    whole = np.asarray(whole[:2048], dtype=np.int64)
    for name, pay in variants.items():
        ks = pay % N
        best = (-99.0, None)
        for sign in (-1, 1):
            for atb in (0, 1):
                ct2 = ((N - 1) - whole) % N if atb else whole
                K = np.concatenate([ks] * (ct2.size // len(ks) + 2))[:ct2.size]
                pi = SW.beam(ct2, K, sign, 0, ct2.size, 64)
                s = Q.score_norm(idx_to_trans(pi))
                if s > best[0]:
                    best = (s, (sign, atb))
        print("  %-12s best %+.3f via sign %+d atbash %d  (%d runes, beam 64)"
              % (name, best[0], best[1][0], best[1][1], whole.size))

    print("\n== verdict inputs ==")
    d = results["code-pages"][0] - results["canon"][0]
    print("best corrected %.3f, best canonical %.3f, difference %+.3f"
          % (results["code-pages"][0], results["canon"][0], d))
    print("confirm bar %.2f, noise maximum %.2f" % (CONF, NULLMAX))
    print("-> %s" % ("neither reads: both below the confirm bar, as before"
                     if max(v[0] for v in results.values()) < CONF else
                     "one crosses the confirm bar; decode and inspect it"))

    out = {k: {"best": v[0], "sign": v[1][0], "atbash": v[1][1], "page": v[1][2]}
           for k, v in results.items()}
    out["difference"] = float(d)
    with open(os.path.join(HERE, "lane_236.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nwrote analysis/lane_236.json")


if __name__ == "__main__":
    main()

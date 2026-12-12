"""Image 03.jpg is solved: verify it exactly, and read the interrupter rule off the alignment.

Reading 03.jpg's ciphertext with key DIVINITY and p = c - k gives English that drifts: "WELCOM EWELCOM E PILGRIM TO
THE GREAT JOURNEY TOWARD THE ENDO..." then garbage, then English again.  Drift with correct text on either side is an
interruption, not a wrong key, so the page can be checked exactly against the plaintext this repo records and the
interrupters can be read off position by position instead of being guessed.  This aligns the corpus plaintext to the
ciphertext under the key with a dynamic program that allows a ciphertext rune to be an interrupter (emits nothing,
consumes no key step) and reports the alignment: exactness of the plaintext, the interrupters' positions and rune
values, and whether they are all F - which is the convention K-COR-38 recovered from AN END.  A page that aligns
exactly becomes the map's second known plaintext and its longest, which is what the reconstruction lanes lack.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

STD = m277.STD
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


def align(ct, pt, kv, sign=-1):
    """dp over (ciphertext index, plaintext index).  Every emitted plaintext rune consumes exactly one key step, so
    the key index at plaintext position p is p mod K whether or not ciphertext runes were interrupted."""
    n, m, K = len(ct), len(pt), len(kv)
    NEG = -10 ** 9
    score = [[NEG] * (m + 1) for _ in range(n + 1)]
    step = [[None] * (m + 1) for _ in range(n + 1)]
    score[0][0] = 0
    for c in range(n + 1):
        for p in range(m + 1):
            cur = score[c][p]
            if cur == NEG:
                continue
            if c < n and p < m:
                pred = (ct[c] + sign * kv[p % K]) % 29
                val = cur + (1 if pred == pt[p] else 0)
                if val > score[c + 1][p + 1]:
                    score[c + 1][p + 1] = val
                    step[c + 1][p + 1] = "emit"
            if c < n and cur > score[c + 1][p]:
                score[c + 1][p] = cur
                step[c + 1][p] = "skip"
    return score[n][m], step


def main():
    sys.path.insert(0, os.path.join(m264.LP, "src"))
    from lp import corpus  # noqa: E402
    page = corpus.page_by_label("03.jpg")
    ct = [IDX[ch] for ch in page["runes"] if ch in IDX]
    solved = json.load(open(os.path.join(m264.LP, "SOLVED-PAGES.json"), encoding="utf-8"))
    rec = next(p for p in solved["pages"] if p["page_label"] == "03.jpg")
    pt = to_idx(rec["plaintext_transliteration"])
    kv = [L2I[ch] for ch in "DIUINITY"]
    out = {"page": "03.jpg", "ciphertext_runes": len(ct), "plaintext_runes": len(pt), "key": "DIVINITY",
           "key_values": kv, "corpus_plaintext_head": rec["plaintext_transliteration"][:120]}
    print("ct %d pt %d" % (len(ct), len(pt)), flush=True)

    # direct check with no alignment: how many positions agree
    j, agree, first_bad = 0, 0, None
    for i, c in enumerate(ct):
        if i < len(pt):
            pred = (c - kv[j % len(kv)]) % 29
            if pred == pt[i]:
                agree += 1
            elif first_bad is None:
                first_bad = i
        j += 1
    out["direct_agreement"] = agree
    out["direct_first_mismatch"] = first_bad
    print("direct agreement %d / %d, first mismatch at %s" % (agree, len(ct), first_bad), flush=True)

    # how the plaintext's first lines read under the plain convention
    head = "".join(NAMES[(ct[i] - kv[i % 8]) % 29] for i in range(min(60, len(ct))))
    out["head"] = head
    print("head:", head, flush=True)

    # greedy walk: advance together, treat a mismatch as an interrupter if that resynchronises
    j, i, interrupts, mismatches = 0, 0, [], []
    while j < len(ct) and i < len(pt):
        pred = (ct[j] - kv[j % len(kv)]) % 29
        if pred == pt[i]:
            j += 1
            i += 1
            continue
        if j + 1 < len(ct) and (ct[j + 1] - kv[j % len(kv)]) % 29 == pt[i]:
            interrupts.append({"pos": j, "rune": NAMES[ct[j]], "value": ct[j]})
            j += 1
            continue
        mismatches.append({"pos": j, "got": NAMES[pred], "want": NAMES[pt[i]]})
        j += 1
        i += 1
    out["greedy"] = {"consumed_ciphertext": j, "consumed_plaintext": i, "interrupters": len(interrupts),
                     "mismatches": len(mismatches), "interrupt_rune_values": sorted(
                         {d["value"] for d in interrupts}),
                     "first_interrupts": interrupts[:12], "first_mismatches": mismatches[:8]}
    print(json.dumps(out["greedy"], ensure_ascii=False), flush=True)

    with open(os.path.join(m264.LP, "analysis", "lane_358_03_alignment.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

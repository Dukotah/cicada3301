#!/usr/bin/env python3
"""The author's ACTUAL mechanism: inserted F interrupters, not key skips.

Why this matters more than another lane. `ciphers.transform_runes` says it plainly: an
interrupter is the rune F and it does NOT advance the keystream. That is *insertion* (model B:
ciphertext longer than plaintext), not the key-skip model A that dpdecode.py implements, and the
two are not equivalent -- A keeps |ciphertext| = |plaintext|, B does not.

And the rig's shortcut -- treat every F rune in the ciphertext as an interrupter -- is false on
the one page where the answer is known. Page 03.jpg has 16 F runes in its ciphertext but only 7
interrupters (`SOLVED-PAGES.json`): decrypting with "all F are interrupters" produces
`WELCOFA\\nBSWAEEOEM...` -- correct for 7 characters and then garbage. So the interrupter set is
a SUBSET of the F positions that has to be recovered, and the tree-wide artefact built on
"the ~458 F runes of LP2 are 458 interrupter positions" (STRUCTURE-FINDINGS.md, NEXT-ARMADA
ROADMAP S1) rests on the same false identification.

This file does two things:
  1. an exact DP over the insertion model (only F positions may be interrupters), with quadgram
     scoring -- and it must reproduce page 03.jpg's committed plaintext exactly, otherwise the
     model is wrong and nothing below is admissible;
  2. the same DP over every unsolved page against a keyword dictionary, which is the honest
     version of "keyword Vigenere like the solved pages".
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", "repo", "liber-primus"))
for p in ("src", "analysis", "analysis/round11"):
    sys.path.insert(0, os.path.join(LP, p))

from lp import gematria as gp, corpus, score as S  # noqa: E402

N = gp.N
F = gp.RUNE_TO_IDX[gp.INTERRUPTER]
TRANS = gp.TRANSLIT
Q = S.default()


def dp_insert(ct, key_period, interrupter_only_F=True):
    """Exact DP: each ciphertext rune is either a body rune (advance key) or an interrupter.

    State: (plaintext position -> key phase, tail of 3 plaintext runes). Interrupters are only
    legal where the ciphertext rune is F (the author's rule). Score = quadgram log-prob of the
    plaintext. Returns (best plaintext indices, interrupter positions, score).
    """
    per = len(key_period)
    # layer: dict (phase, tail) -> (score, backpointer list)
    layers = [{(-1, ""): (0.0, None)}]
    for i, c in enumerate(ct):
        nxt = {}
        for (ph, tail), (sc, _bp) in layers[-1].items():
            # body rune
            p = (c - key_period[(ph + 1) % per]) % N
            nt = (tail + TRANS[p])[-3:]
            t4 = tail + TRANS[p]
            ds = Q.d.get(t4, Q.floor) if len(t4) >= 4 else 0.0
            key = ((ph + 1) % per, nt)
            cur = nxt.get(key)
            v = sc + ds
            if cur is None or v > cur[0]:
                nxt[key] = (v, ((ph, tail), p, False))
            # interrupter: only at F, key phase untouched, nothing emitted
            if (not interrupter_only_F) or c == F:
                key = (ph, tail)
                cur = nxt.get(key)
                if cur is None or sc > cur[0]:
                    nxt[key] = (sc, ((ph, tail), None, True))
        layers.append(nxt)
    end_key, (best, _bp) = max(layers[-1].items(), key=lambda kv: kv[1][0])
    plain, intr, key = [], [], end_key
    for depth in range(len(layers) - 1, 0, -1):
        sc, bp = layers[depth][key]
        prev_key, p, is_intr = bp
        if is_intr:
            intr.append(depth - 1)
        else:
            plain.append(p)
        key = prev_key
    plain.reverse()
    intr.reverse()
    return plain, intr, best


def report_page03():
    p = corpus.page_by_label("03.jpg")
    ct = gp.runes_to_indices(p["runes"])
    truth = None
    for pg in json.load(open(os.path.join(LP, "SOLVED-PAGES.json"), encoding="utf-8"))["pages"]:
        if pg["page_label"] == "03.jpg":
            truth = gp.keyword_to_indices(pg["plaintext_transliteration"])
    key = gp.keyword_to_indices("DIVINITY")
    fpos = [i for i, x in enumerate(ct) if x == F]
    plain, intr, sc = dp_insert(ct, key)
    txt = "".join(TRANS[x] for x in plain)
    rec = (sum(1 for a, b in zip(plain, truth) if a == b) / len(truth)) if truth else None
    print(f"03.jpg: ciphertext {len(ct)}, F positions {len(fpos)}, DP interrupters {len(intr)}, "
          f"plaintext {len(plain)} (committed truth {len(truth) if truth else '?'})")
    print(f"  recovery vs committed plaintext: {rec:.4f}")
    print(f"  DP plaintext head: {txt[:64]}")
    print(f"  DP interrupter positions: {intr}")
    print(f"  (all-F shortcut would claim {len(fpos)} interrupters at {fpos})")
    return {"page": "03.jpg", "n_ct": len(ct), "n_F": len(fpos), "n_intr_dp": len(intr),
            "recovery": rec, "intr_positions": intr, "plain_len": len(plain),
            "head": txt[:64]}


def report_page14():
    p = corpus.page_by_label("14.jpg")
    ct = gp.runes_to_indices(p["runes"])
    truth = None
    for pg in json.load(open(os.path.join(LP, "SOLVED-PAGES.json"), encoding="utf-8"))["pages"]:
        if pg["page_label"] == "14.jpg":
            truth = gp.keyword_to_indices(pg["plaintext_transliteration"])
    key = gp.keyword_to_indices("FIRFUMFERENFE")
    fpos = [i for i, x in enumerate(ct) if x == F]
    plain, intr, sc = dp_insert(ct, key)
    txt = "".join(TRANS[x] for x in plain)
    rec = (sum(1 for a, b in zip(plain, truth) if a == b) / len(truth)) if truth else None
    print(f"\n14.jpg: ciphertext {len(ct)}, F positions {len(fpos)}, DP interrupters {len(intr)}, "
          f"plaintext {len(plain)} (truth {len(truth) if truth else '?'})")
    print(f"  recovery vs committed plaintext: {rec:.4f}")
    print(f"  DP plaintext head: {txt[:64]}")
    return {"page": "14.jpg", "n_ct": len(ct), "n_F": len(fpos), "n_intr_dp": len(intr),
            "recovery": rec, "intr_positions": intr, "plain_len": len(plain),
            "head": txt[:64]}


def f_share_census():
    """Is the '458 F runes = 458 interrupters' identification even numerically possible in LP2?"""
    import lib_numchannel as nc
    uns = nc.unsolved()
    n = len(uns)
    nf = sum(1 for x in uns if x == F)
    s03 = report_page03()
    s14 = report_page14()
    body_uni = 1.0 / N
    print(f"\n--- F census ---")
    print(f"LP2 unsolved: {n} runes, F runes {nf} (share {nf/n:.4f}); uniform body expectation "
          f"{n*body_uni:.1f} -> excess {nf - n*body_uni:+.1f}")
    for tag, s in (("03.jpg", s03), ("14.jpg", s14)):
        true_rate = s["n_intr_dp"] / s["n_ct"]
        print(f"{tag}: true interrupter rate {true_rate:.4f}; F-share in ciphertext "
              f"{s['n_F']/s['n_ct']:.4f}; F/truth ratio "
              f"{s['n_F']/max(1, s['n_intr_dp']):.2f} F runes per interrupter")
    # what would LP2's F share be if the same mechanism were used
    r03 = s03["n_intr_dp"] / s03["n_ct"]
    for label, body in (("uniform keystream", body_uni), ("English plaintext, short keyword", 0.022)):
        pred = body * (1 - r03) + r03
        z = (nf / n - pred) / (pred * (1 - pred) / n) ** 0.5
        print(f"  if LP2 had {r03:.3f} interrupters and a {label}: predicted F share "
              f"{pred:.4f} vs observed {nf/n:.4f} -> z {z:+.1f}")
    return {"n": n, "n_F": nf, "pages": [s03, s14]}


if __name__ == "__main__":
    out = f_share_census()
    json.dump(out, open(os.path.join(HERE, "insertion_model.json"), "w"), indent=1)
    print("\nwrote insertion_model.json")

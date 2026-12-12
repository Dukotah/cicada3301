"""Lane 389: the interrupter pattern is recoverable, and it is what the phase fault was.

Lane 388's subset search over the fourteen F runes of master block 2 lands on {48, 74, 84, 132, 159, 160, 250} and the block
reads WELCOME, PILGRIM TO THE GREAT JOURNEY TOWARD THE END OF ALL THINGS. IT IS NOT AN EASY TRIP. BUT FOR THOSE... -- the
documented plaintext of 03.jpg, where the fixed-phase decode gave only its first sixty-five runes and then noise.

This lane puts that on a footing that does not depend on how a transliteration happens to spell NG and TH: it converts the
documented plaintext to runes with the rig's own converter and compares rune for rune, reports the best pattern's agreement
against the no-skip baseline and against a null of random skip sets of the same size, and prints the whole recovered page.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_388_interrupters as l388  # noqa: E402
import qscreen  # noqa: E402
from lane_293_certificate import lexicon  # noqa: E402
from lane_301_phrase_certificate import phrase_score  # noqa: E402
from lp import corpus  # noqa: E402

N = 29
IDX = l384.IDX
F_RUNE = 0


def main():
    QLOG = qscreen.quad_table()
    lex = lexicon()
    pages = l384.m277.parse_master()
    doc = l388.doc_letters("03.jpg")
    doc_runes = np.array(l384.m264.to_idx(doc), dtype=np.int64)
    print("documented letters %d -> runes %d" % (len(doc), len(doc_runes)), flush=True)

    out = {}
    for block, rot, sl in ((2, 0, (0, 251)), (3, 4, (251, 394))):
        ct = np.array([IDX[c] for c in pages[block - 1]], dtype=np.int64)
        key = l388.key_idx("DIUINITY")
        exp = doc_runes[sl[0]:sl[1]]
        rows = l388.search(ct, key, rot, -1, lex, QLOG, max_skip=15)
        best_agree, best = 0.0, None
        for r in rows[:400]:
            pl = l388.decode_skip(ct, key, rot, -1, set(r["skips"]))
            m = min(len(pl), len(exp))
            agree = float((pl[:m] == exp[:m]).mean()) if m else 0.0
            if agree > best_agree:
                best_agree, best = agree, (r, pl)
        zero = l388.decode_skip(ct, key, rot, -1, set())
        m0 = min(len(zero), len(exp))
        base = float((zero[:m0] == exp[:m0]).mean()) if m0 else 0.0
        # null: random skip sets of the same size as the best
        rng = np.random.default_rng(4242)
        fpos = [i for i, c in enumerate(ct) if c == F_RUNE]
        nulls, covs = [], []
        if best is not None:
            nskip = len(best[0]["skips"])
            for _ in range(400):
                s = set(rng.choice(fpos, size=min(nskip, len(fpos)), replace=False).tolist())
                pl = l388.decode_skip(ct, key, rot, -1, s)
                m = min(len(pl), len(exp))
                nulls.append(float((pl[:m] == exp[:m]).mean()) if m else 0.0)
                covs.append(float(phrase_score(l384.translit(pl), lex)["covered"]))
        print("block %2d  best agreement %.3f (skips %s)   no-skip %.3f   null mean %.3f max %.3f"
              % (block, best_agree, best[0]["skips"] if best else None, base,
                 float(np.mean(nulls)) if nulls else -1, float(np.max(nulls)) if nulls else -1), flush=True)
        if covs:
            print("          coverage: best %.3f   random-pattern null mean %.3f max %.3f"
                  % (best[0]["phrase"]["covered"], float(np.mean(covs)), float(np.max(covs))), flush=True)
        if best is not None:
            txt = l384.translit(best[1])
            ps = phrase_score(txt, lex)
            print("  text: %s" % txt, flush=True)
            print("  phrase: %s" % ps, flush=True)
            out[str(block)] = {"skips": best[0]["skips"], "agree": round(best_agree, 3), "no_skip": round(base, 3),
                               "null_mean": round(float(np.mean(nulls)), 3) if nulls else None,
                               "null_max": round(float(np.max(nulls)), 3) if nulls else None,
                               "text": txt, "phrase": ps, "exp_len": int(len(exp))}
    json.dump(out, open(os.path.join(HERE, "lane_389_interrupter_pattern.json"), "w"), indent=1)


if __name__ == "__main__":
    main()

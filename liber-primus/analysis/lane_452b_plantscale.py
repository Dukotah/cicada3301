"""Lane 452b: is the shared-key test powered at forty runes once the plant is corpus-sized?

Lane 451's forty-rune plant had 1 440 runes, which is 36 per class - a sixth of what the corpus offers.
Its failure therefore says nothing about the corpus, and lane 452's soft-EM attempt to fix the phase
made things worse (15 % against 100 % for plain hard EM at L=20 on a corpus-sized plant), so the phase
was never the problem: the data were.

The plant is rebuilt at the corpus's own scale - fifty-six blocks of the real lengths, plaintext from an
order-2 Markov chain fitted to the twelve cleartext pages, one random key of L runes, one random offset
per block - and hard EM is run on it.  If the key comes back, the corpus run at that length is a real
test; if it does not, forty and sixty stay open and the map must say so.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import lane_384_phrase_keys as l384  # noqa: E402
import lane_451_em_shared_key as l451  # noqa: E402
import lane_452_soft_em as l452  # noqa: E402

PATH = os.path.join(HERE, "lane_452b_plantscale.json")


def main():
    argv = sys.argv[1:]
    lengths = [int(a) for a in argv if a.isdigit()] or [40, 60, 80]
    out = json.load(open(PATH)) if os.path.exists(PATH) else {}
    out.setdefault("plant", {})
    for L in lengths:
        if str(L) in out["plant"]:
            print("present plant L=%d" % L)
            continue
        pts, key, offs, blocks = l452.plant_corpus(L, seed=453 + L)
        total, est, hard = l451.em(blocks, L, l452.logq, restarts=6, iters=60, seed=7)
        rec = dict(L=L, blocks=len(blocks), runes=int(sum(len(b) for b in blocks)),
                   hit=round(l452.hit_rate(est, key), 3), ll=round(float(total), 1),
                   coverage=round(l452.coverage(blocks, est, hard), 4),
                   true_coverage=round(float(np.mean(
                       [float(l451.phrase_score(l384.translit(p), l452.lex)["covered"]) for p in pts])), 4),
                   method="hard EM, six starts, corpus-scale plant")
        out["plant"][str(L)] = rec
        print("plant L=%2d: %d blocks %d runes, key recovered %.2f, coverage %.4f (true %.4f)"
              % (L, rec["blocks"], rec["runes"], rec["hit"], rec["coverage"], rec["true_coverage"]), flush=True)
        with open(PATH, "w") as fh:
            json.dump(out, fh, indent=2, sort_keys=True)
            fh.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

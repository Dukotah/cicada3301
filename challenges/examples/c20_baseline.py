"""C20 baseline: what the repo's committed decoder gets on the three sealed tiers, blind. Reads ONLY the published
challenges/c20/tier{1,2,3}.txt; needs no private file.

    python challenges/examples/c20_baseline.py

The C3 reference beam (skipdecode.beam_decode, the decoder C9/C11 use) needs a key and there is no key to hand it,
so it is handed the repo's own candidate keywords (data/keys/thematic.txt) as repeating Vigenere keys over the first
120 runes of each tier. A hit is an English score above the wrong-key range (English is about -2.2 to -4.5 per
quadgram, noise below -6). Expected: no read on any tier. That is the "blind" row: a floor, not a result.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import _common as C  # noqa: E402
import _heavy as H  # noqa: E402
import skipdecode as sk  # noqa: E402
from lp import gematria as gp  # noqa: E402

TIERS = os.path.join(C.ROOT, "challenges", "c20")


def load(t):
    return gp.runes_to_indices(open(os.path.join(TIERS, f"tier{t}.txt"), encoding="utf-8").read())


def main():
    kws = [w.strip() for w in open(os.path.join(C.LP, "data", "keys", "thematic.txt"), encoding="utf-8") if w.strip()]
    print("C3 reference beam, handed each thematic keyword as a repeating key (first 120 runes of each tier)")
    for t in (1, 2, 3):
        c = load(t)[:120]
        t0, best, scores = time.time(), (-99, None), []
        for w in kws:
            try:
                kw = gp.keyword_to_indices(w)
            except ValueError:
                continue
            K = [kw[i % len(kw)] for i in range(400)]
            sc = H.english_score(sk.beam_decode(c, K, sign=-1, o=0, beam_w=60, max_skip=3)["plain_idx"])
            scores.append(sc)
            if sc > best[0]:
                best = (sc, w)
        print(f"  tier {t}: best {best[0]:.2f} ({best[1]}) over {len(scores)} keys; median "
              f"{sorted(scores)[len(scores) // 2]:.2f}; {time.time() - t0:.0f}s -> "
              f"{'HIT' if best[0] > -5.0 else 'no read'}")


if __name__ == "__main__":
    main()

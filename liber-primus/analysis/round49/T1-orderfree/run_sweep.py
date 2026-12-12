"""R49-T1 order-free sweep of Cicada-style key families (PREREG.md).

    python run_sweep.py numeric|null|words

Each family is a keystream (values mod 29). For every start in STARTS (55 page starts, 8 section starts, 17 paragraph
starts, deduplicated) x sign in {-1,+1} x key offset in [0, OFFMAX), decode ct[start:start+120] with the key-skip beam
and record IoC*29. Screen bar and confirmation are in PREREG.md. The 'null' family set is the identical sweep on
uniform random keystreams (one per real family), which is the matched null for the max over a family.
"""
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import r49lib as L          # noqa: E402
import t1lib as T           # noqa: E402

N = 29
L1 = 120
W = 8
OFFMAX = 25000
TOPK = 40


def setup():
    C = L.corpora()
    logf = np.log(np.mean([L.unigram(C[r][0]) for r in L.REGISTERS if len(C[r][0]) > 5000], axis=0))
    S = L.lp2_structure()
    starts = sorted(set(S["page_starts"]) | set(S["sect_starts"]) | set(S["para_starts"]))
    starts = [s for s in starts if s + 480 <= len(S["ct"])] + [len(S["ct"]) - 480]
    return logf, S["ct"], sorted(set(starts))


def gp_word_key(word):
    from lp import gematria as gp
    import skipdecode as sk                      # validated english -> rune index mapping
    return np.array(sk.eng_to_idx(word), dtype=np.int64)


def word_families():
    sys.path.insert(0, os.path.join(L.LP, "analysis", "campaign18_skip"))
    words = ["DIVINITY", "FIRFUMFERENFE", "CIRCUMFERENCE", "PRIMES", "SACRED", "INSTAR", "EMERGENCE", "CICADA",
             "LIBERPRIMUS", "PRIMUS", "LIBER", "WISDOM", "KOAN", "PARABLE", "WELCOME", "PILGRIM", "MOBIUS",
             "TOTIENT", "TUNNELING", "SURFACE", "DEEPWEB", "SELF", "SHADOWS", "INTERCONNECTEDNESS", "ENLIGHTENMENT",
             "CONSUMPTION", "PRESERVATION", "ADHERENCE", "CONSCIOUSNESS", "DIVINE", "ANEND", "THEEND", "MASTER",
             "STUDENT", "INNOCENCE", "WARNING", "TRUTH", "CIRCLE", "MOBIUSSTRIP", "THELOSS", "OURSELVES",
             "ANINSTRUCTION", "QUESTIONALLTHINGS", "THEPRIMESARESACRED", "THETOTIENTFUNCTIONISSACRED",
             "ALLTHINGSSHOULDBEENCRYPTED", "KNOWTHIS", "IAM", "3301", "CICADATHREETHREEZEROONE", "FIBONACCI",
             "LIBERPRIMUSISTHEWAY", "AMASSTHEWISDOM", "ENCRYPTED", "UNREASONABLE", "BELIEVENOTHING",
             "DOTHEWORK", "ANDNOTHINGSHOULDBE", "SPIRAL", "GEMATRIA", "RUNES", "FUTHORC", "ODIN", "BOOKOFTHELAW",
             "AGRIPPA", "THELEMA", "CROWLEY", "BLAKE", "MABINOGION", "KING", "JESTER", "LIGHT", "DARKNESS"]
    fam = {}
    for w in words:
        if any(ch.isdigit() for ch in w):
            continue
        k = gp_word_key(w)
        if len(k) == 0:
            continue
        fam["word_" + w] = np.tile(k, OFFMAX // len(k) + 600)[:OFFMAX + 600]
    return fam


def run(families, tag, adv=1, intr=0):
    logf, ct, starts = setup()
    out_rows = []
    hist = {}
    bins = np.linspace(0.5, 3.0, 251)
    t0 = time.time()
    for name, key in families.items():
        key = np.ascontiguousarray(key.astype(np.int64))
        offmax = min(OFFMAX, len(key) - 4 * L1)
        if name.startswith("word_"):             # periodic: only phases matter
            period = int(name and len(gp_word_key(name[5:])))
            offmax = min(offmax, period)
        offs = np.arange(offmax, dtype=np.int64)
        h = np.zeros(len(bins) - 1, np.int64)
        best = []
        for st in starts:
            c = np.ascontiguousarray(ct[st:st + L1])
            for s in (-1, 1):
                v = np.zeros(len(offs))
                if adv == 1 and intr == 0:
                    T.sweep(c, key, offs, s, L1, W, logf, v)
                else:
                    T.sweep_v(c, key, offs, s, L1, W, logf, adv, intr, v)
                h += np.histogram(v, bins)[0]
                top = np.argsort(-v)[:TOPK]
                best.extend((float(v[t]), int(st), int(s), int(offs[t])) for t in top)
        best.sort(reverse=True)
        best = best[:TOPK]
        hist[name] = h.tolist()
        out_rows.append(dict(family=name, n_decodes=int(len(offs) * len(starts) * 2), top=best))
        print(tag, name, len(offs), "max", round(best[0][0], 3), best[0][1:], round(time.time() - t0), "s",
              flush=True)
        json.dump(dict(L=L1, W=W, starts=starts, bins=bins.tolist(), hist=hist, rows=out_rows),
                  open(os.path.join(HERE, f"sweep_{tag}.json"), "w"))


def main():
    what = sys.argv[1]
    adv = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    intr = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    sfx = "" if (adv, intr) == (1, 0) else f"_a{adv}i{intr}"
    if what == "numeric":
        run(T.numeric_streams(OFFMAX + 600), "numeric" + sfx, adv, intr)
    elif what == "null":
        rng = np.random.default_rng(49202)
        fams = {f"rand{i:02d}": rng.integers(0, N, OFFMAX + 600) for i in range(17)}
        run(fams, "null" + sfx, adv, intr)
    elif what == "words":
        sys.path.insert(0, os.path.join(L.LP, "analysis", "campaign18_skip"))
        run(word_families(), "words" + sfx, adv, intr)


if __name__ == "__main__":
    main()

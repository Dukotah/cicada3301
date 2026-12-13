"""Lane 545: the doublet rate is a fingerprint of the keystream's differences, not a constant 1/29.

The finding this lane starts from, measured in lane 544 and not recorded anywhere in the map before it:

    page 3  (vigenere DIVINITY,     exact 216/216, no filter possible)  plaintext 10/209 = 4.78 %  ciphertext 3/216 = 1.39 %
    page 14 (vigenere FIRFUMFERENFE, exact 136/136, no filter possible)  plaintext  5/134 = 3.73 %  ciphertext 0/136 = 0.00 %
    body (51 unsolved pages)                                                            ciphertext 82/11744 = 0.70 %

Both pages decrypt exactly under a plain periodic key, so no repair, redraw or skip took place on them - and yet their
ciphertexts carry 3 doubles in 352 pairs where the standard null says 12.1.  The mechanism that is supposed to explain
the body's deficit was not present on the pages that show the same deficit.  So the deficit is not evidence of a
mechanism at all: it is what additive enciphering of *this text* looks like.

The arithmetic behind it is one line.  A doublet in c = p + k happens exactly when

    p_i - p_(i-1)  ==  - (k_i - k_(i-1))   (mod 29)

so the rate is the *product* of two difference distributions, not a constant:

    rate  =  sum_v  q(v) * r(-v)      q = plaintext adjacent differences, r = keystream adjacent differences

The map has measured every deficit against 1/29, which is that product only when q is uniform.  This book's q is not
uniform - transliteration collapses TH/NG/EO and the stream has no spaces, so q is concentrated - and r is not uniform
either for a key that is periodic, smooth, or drawn from real text.  Their product is far below 1/29 with nothing
filtering anything.

Pre-registered.  Each arm is scored by reaction, not by hand-waving: an arm "predicts the corpus" if its predicted rate
lies inside the binomial 95 % band of the observed 82 / 11744, and "is excluded" if that band lies outside the arm's own
95 % band.  The honest caveat is stated in the record and not buried: this filter assumes there is *no* repeat filter.
If a repair mechanism exists, any r can produce 0.70 % and the filter decides nothing.  What the filter does decide is
which families survive *without* invoking a mechanism - and that is the parsimony question the mechanism branch has been
answering by assumption.
"""
import json
import os
import random
import sys
from collections import Counter

N = 29
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, HERE)
import lp.gematria as gp  # noqa: E402
import lp.ciphers as lc  # noqa: E402

OUT = os.path.join(HERE, "lane_545_doublet_fingerprint.json")
DATASET = os.path.join(ROOT, "dataset", "liber_primus.json")
BODY_OBS, BODY_PAIRS = 82, 11744
SOLVED_ADD = {3: "DIVINITY", 14: "FIRFUMFERENFE"}
BIJECT = (1, 5, 6)


def load_pages():
    d = json.load(open(DATASET))
    return {int(p["page"]): p["runes"] for p in d["pages"]}


def idx_of(text, interrupter=None):
    out = []
    for ch in text:
        if ch not in gp.RUNE_TO_IDX:
            continue
        if interrupter is not None and ch == interrupter:
            continue
        out.append(gp.RUNE_TO_IDX[ch])
    return out


def diffs(x):
    return Counter((x[i] - x[i - 1]) % N for i in range(1, len(x)))


def norm(c):
    t = float(sum(c.values())) or 1.0
    return {v: k / t for v, k in c.items()}


def prod(q, r):
    """rate = sum_v q(v) * r(-v)"""
    return sum(q.get(v, 0.0) * r.get((-v) % N, 0.0) for v in range(N))


def band(p, n, z=1.96):
    se = (p * (1 - p) / n) ** 0.5
    return max(0.0, p - z * se), p + z * se


def english_key(n, path=None):
    """prose as a keystream: KJV letters mapped into the 29-rune alphabet"""
    path = path or os.path.join(ROOT, "data", "kjv.txt")
    per = {"F": "F", "U": "U", "V": "U", "O": "O", "R": "R", "C": "C", "K": "C", "G": "G", "W": "W", "H": "H",
           "N": "N", "I": "I", "J": "J", "P": "P", "X": "X", "S": "S", "Z": "S", "T": "T", "B": "B", "E": "E",
           "M": "M", "L": "L", "D": "D", "A": "A", "Y": "Y", "Q": "C"}
    idx, buf = [], ""
    with open(path, errors="ignore") as fh:
        for ch in fh.read(400000):
            up = ch.upper()
            if up in per:
                buf += per[up]
                if len(buf) >= 2:
                    idx.extend(gp.keyword_to_indices(buf))
                    buf = ""
            if len(idx) >= n:
                break
    return idx[:n]


def main():
    pages = load_pages()
    body = [p for p in sorted(pages) if p not in SOLVED_ADD and p not in BIJECT and p != 0]
    out = {"body": dict(doubles=BODY_OBS, pairs=BODY_PAIRS, rate=round(BODY_OBS / float(BODY_PAIRS), 5))}
    lo, hi = band(BODY_OBS / float(BODY_PAIRS), BODY_PAIRS)
    out["body"]["band95"] = [round(lo, 5), round(hi, 5)]
    print("observed body %.5f  band95 [%.5f, %.5f]  (pairs %d)" % (BODY_OBS / float(BODY_PAIRS), lo, hi, BODY_PAIRS))

    # q: this book's plaintext differences.  Pages 3 and 14 are decrypted; the bijection pages ARE their plaintext.
    q_src = []
    per_page = {}
    for page, kw in SOLVED_ADD.items():
        pt = lc.vigenere_decrypt(pages[page], kw, sign=-1, interrupters=True)[1]
        q_src.extend(pt)
        ct = idx_of(pages[page], gp.INTERRUPTER)
        per_page[page] = dict(key=kw, pt_doubles=sum(1 for i in range(1, len(pt)) if pt[i] == pt[i - 1]),
                             pt_pairs=len(pt) - 1,
                             ct_doubles=sum(1 for i in range(1, len(ct)) if ct[i] == ct[i - 1]),
                             ct_pairs=len(ct) - 1)
    for page in BIJECT:
        q_src.extend(idx_of(pages[page]))
    q = norm(diffs(q_src))
    out["q"] = dict(n=len(q_src), top=sorted(q.items(), key=lambda x: -x[1])[:6],
                    p_zero=round(q.get(0, 0.0), 5))
    out["unfiltered_pages"] = per_page
    print("book plaintext: %d runes, q(0)=%.4f, top differences %s"
          % (len(q_src), q.get(0, 0.0), [v for v, _ in out["q"]["top"][:4]]))
    for page, r in per_page.items():
        print("  page %-2d %-13s plaintext %2d/%3d = %.4f   ciphertext %d/%3d = %.4f"
              % (page, r["key"], r["pt_doubles"], r["pt_pairs"], r["pt_doubles"] / float(r["pt_pairs"]),
                 r["ct_doubles"], r["ct_pairs"], r["ct_doubles"] / float(r["ct_pairs"])))

    # r for each candidate keystream shape
    m = max(len(q_src), 4096)
    rng = random.Random(4451)
    arms = {}
    arms["iid uniform (the 1/29 null)"] = [rng.randrange(N) for _ in range(m)]
    for kw in ("DIVINITY", "FIRFUMFERENFE", "CIRCUMFERENCE"):
        key = gp.keyword_to_indices(kw)
        arms["periodic " + kw] = [key[i % len(key)] for i in range(m)]
    walk, cur = [], 0
    for _ in range(m):
        cur = (cur + rng.choice([0, 1, -1])) % N
        walk.append(cur)
    arms["smooth +-1 walk"] = walk
    try:
        arms["prose running key (KJV)"] = english_key(m)
    except Exception as exc:  # noqa: BLE001
        print("  KJV arm skipped:", exc)
    try:
        import lane_520_families as l520
        for fam in ("mt19937", "glibc", "py27", "java"):
            arms["generator/" + fam] = [int(v) for v in l520.family_stream(fam, 0, m)]
    except Exception as exc:  # noqa: BLE001
        print("  generator arms skipped:", exc)

    res = {}
    for label, st in arms.items():
        r = norm(diffs(st))
        pred = prod(q, r)
        # and the empirical version: encipher this book's own plaintext with the stream and count
        ct = [(q_src[i] + st[i]) % N for i in range(min(len(st), len(q_src)))]
        emp = sum(1 for i in range(1, len(ct)) if ct[i] == ct[i - 1]) / float(len(ct) - 1)
        rlo, rhi = band(pred, BODY_PAIRS)
        verdict = ("predicts the corpus" if lo <= pred <= hi else
                   "EXCLUDED by the corpus rate" if (rhi < lo or rlo > hi) else "unresolved")
        res[label] = dict(predicted=round(pred, 5), empirical_on_book_prose=round(emp, 5),
                          dk_distinct=len(r), band_of_prediction=[round(rlo, 5), round(rhi, 5)], verdict=verdict)
        print("  %-28s predicted %.5f  (band %.5f-%.5f)  on book prose %.5f  dk distinct %2d  %s"
              % (label, pred, rlo, rhi, emp, len(r), verdict))
    out["arms"] = res
    out["caveat"] = ("every arm here assumes no repeat filter; if a repair mechanism exists any r can be made to "
                     "produce 0.70 %, so this decides only which families survive without invoking a mechanism")
    json.dump(out, open(OUT, "w"), indent=2, sort_keys=True)
    print("\nwrote", OUT)


# ---------------------------------------------------------------- part B: the control pages, measured not modelled
def partB():
    """Two pages in this book are additive, periodic and exactly reconstructable, so no filter can have touched them.

    Their plaintexts differ sharply in kind - page 3's carries 10 doubled runes in 209 pairs, page 14's 5 in 134 - and
    their keys differ in how many distinct adjacent differences they take.  That makes them the only *direct* measurement
    of what an unfiltered additive cipher does to this book's text: encipher, count, no model in between.

    The comparison against the body is a two-by-two table, so it is scored exactly (hypergeometric) rather than with a
    normal approximation: with four control events the control rate carries a wide interval, and the honest question is
    only whether the body is distinguishable from it.
    """
    from math import comb
    pages = load_pages()
    rows, cpairs, cdoub = {}, 0, 0
    for page, kw in SOLVED_ADD.items():
        pt = lc.vigenere_decrypt(pages[page], kw, sign=-1, interrupters=True)[1]
        key = gp.keyword_to_indices(kw)
        ks = [key[i % len(key)] for i in range(len(pt))]
        ct = [(pt[i] + ks[i]) % N for i in range(len(pt))]
        d = sum(1 for i in range(1, len(ct)) if ct[i] == ct[i - 1])
        pairs = len(ct) - 1
        q, r = norm(diffs(pt)), norm(diffs(ks))
        pred = prod(q, r)
        rows[page] = dict(key=kw, key_len=len(key), reconstruct_exact=len(ct), pairs=pairs, ct_doubles=d,
                          ct_rate=round(d / float(pairs), 5), model_independence=round(pred, 5),
                          uniform_null=round(1.0 / N, 5), retention_vs_uniform=round(d / float(pairs) * N, 4),
                          pt_doubles=sum(1 for i in range(1, len(pt)) if pt[i] == pt[i - 1]))
        cpairs += pairs
        cdoub += d
        print("page %-2d %-13s key L=%-2d  ct %d/%-3d = %.5f  model %.5f  retention vs 1/29 %.3f  (pt %d/%d doubled)"
              % (page, kw, len(key), d, pairs, d / float(pairs), pred, d / float(pairs) * N,
                 rows[page]["pt_doubles"], pairs))

    def hyper(a, b, c, d):
        """exact one-sided p for the table [[a,b],[c,d]] over all tables at most as likely under the margins"""
        n = a + b + c + d
        r1, c1 = a + b, a + c

        def pr(x):
            return comb(r1, x) * comb(n - r1, c1 - x) / float(comb(n, c1))

        p0 = pr(a)
        return sum(pr(x) for x in range(0, min(r1, c1) + 1) if pr(x) <= p0)

    p_one = hyper(BODY_OBS, BODY_PAIRS - BODY_OBS, cdoub, cpairs - cdoub)
    ctl = dict(doubles=cdoub, pairs=cpairs, rate=round(cdoub / float(cpairs), 5),
               retention_vs_uniform=round(cdoub / float(cpairs) * N, 4))
    out = dict(control_pages={str(k): v for k, v in rows.items()}, control_pooled=ctl,
               body=dict(doubles=BODY_OBS, pairs=BODY_PAIRS, rate=round(BODY_OBS / float(BODY_PAIRS), 5),
                         retention_vs_uniform=round(BODY_OBS / float(BODY_PAIRS) * N, 4)),
               fisher_one_sided_body_vs_control=round(p_one, 4),
               reading=("the body's rate is not distinguishable from the two unfiltered control pages, and both sit "
                        "far below 1/29, so the 5x deficit the mechanism branch is built on compares the corpus to a "
                        "null this book's own text does not satisfy"))
    print("\ncontrol pooled %d/%d = %.5f (retention vs 1/29 %.3f)   body %d/%d = %.5f (%.3f)   exact one-sided p = %.4f"
          % (cdoub, cpairs, cdoub / float(cpairs), cdoub / float(cpairs) * N,
             BODY_OBS, BODY_PAIRS, BODY_OBS / float(BODY_PAIRS), BODY_OBS / float(BODY_PAIRS) * N, p_one))
    prev = json.load(open(OUT)) if os.path.exists(OUT) else {}
    prev["control"] = out
    json.dump(prev, open(OUT, "w"), indent=2, sort_keys=True)
    print("wrote", OUT)
    return out


if __name__ == "__main__":
    main()
    partB()

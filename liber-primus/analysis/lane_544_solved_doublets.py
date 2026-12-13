"""Lane 544: the repeat census split by rune, and the known-plaintext pages read under the same census.

Why this lane exists.  Every reading of the body's repeat deficit so far pools all 29 runes into one count: 86 doubles in
12 901 pairs, retention 0.1965 against a uniform 1/29.  But the alphabet is not homogeneous in kind.  Index 0 (F) is used
as a separator on several solved pages - the encipherer passes it through and does not advance the keystream - so an F
next to an F is two separators touching, not two cipher runes colliding.  If the 86 are mostly F, then the deficit is
about a separator convention and not about a filter over outputs at all, and every mechanism built on the pooled number
(advance, redraw, V-NULL) is answering the wrong question.

The second half is the one that decides whether the mechanism split can ever be adjudicated.  Pages 03 and 14 are the
only pages in this book whose plaintext *and* key are both known, and both keys are periodic and explicit (DIVINITY,
length 8; FIRFUMFERENFE, length 13).  Under pure addition there is no free parameter left: c_i = p_i + k_i exactly, which
is why they reproduce.  So their ciphertext is a direct observation of a cipher this project can fully reconstruct, and
the census over them is the base rate the body has to be compared *against*:

  if they sit at 1/29   the filter did not run on the pages whose cipher is known, so those pages cannot discriminate
                        advance from redraw, and no argument that leans on them can carry that weight;
  if they sit near the body's 0.1965   the filter ran there too - which the exact periodic reconstruction forbids unless
                        the reconstruction absorbs it, and that would be a contradiction worth finding.

Pre-registered: a page is "suppressed" only if its retention falls below 0.1965's 95 % binomial upper bound computed from
its own pair count.  Anything else is reported as uninformative, not as null.
"""
import json
import os
import sys
from collections import Counter

N = 29
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
import lp.gematria as gp  # noqa: E402
import lp.ciphers as lc  # noqa: E402

DATASET = os.path.join(ROOT, "dataset", "liber_primus.json")
OUT = os.path.join(HERE, "lane_544_solved_doublets.json")

SOLVED = {3: ("DIVINITY", -1, True), 14: ("FIRFUMFERENFE", -1, True)}


def load_pages():
    d = json.load(open(DATASET))
    pages = {}
    for p in d["pages"]:
        pages[int(p["page"])] = p["runes"]
    return pages


def census(runes_text, interrupter=None):
    """adjacent-equal census over the enciphered runes only; interrupter passes through uncounted."""
    idx, keep = [], []
    for ch in runes_text:
        if ch not in gp.RUNE_TO_IDX:
            continue
        if interrupter is not None and ch == interrupter:
            keep.append(False)
            idx.append(gp.RUNE_TO_IDX[ch])
            continue
        keep.append(True)
        idx.append(gp.RUNE_TO_IDX[ch])
    pairs = doubles = 0
    by_rune = Counter()
    for i in range(1, len(idx)):
        if not (keep[i] and keep[i - 1]):
            continue
        pairs += 1
        if idx[i] == idx[i - 1]:
            doubles += 1
            by_rune[gp.IDX_TO_TRANS[idx[i]]] += 1
    return dict(pairs=pairs, doubles=doubles, by_rune=dict(by_rune))


def retain(doubles, pairs):
    return round(doubles * N / float(pairs), 4) if pairs else None


def run():
    pages = load_pages()
    out = {"dataset": "dataset/liber_primus.json", "pages": {}, "body": {}}

    # ---- body: pooled, then split by rune, then with F excluded from the census
    body_pages = [p for p in sorted(pages) if p not in SOLVED and p not in (1, 5, 6, 0)]
    for tag, interrupter in (("raw", None), ("f_excluded", gp.INTERRUPTER)):
        tot_p = tot_d = 0
        by = Counter()
        for p in body_pages:
            c = census(pages[p], interrupter)
            tot_p += c["pairs"]
            tot_d += c["doubles"]
            for k, v in c["by_rune"].items():
                by[k] += v
        out["body"][tag] = dict(pages=len(body_pages), pairs=tot_p, doubles=tot_d,
                                rate=round(tot_d / float(tot_p), 5) if tot_p else None,
                                retention=retain(tot_d, tot_p), by_rune=dict(by.most_common()))
        print("%-11s %2d pages  %5d pairs  %3d doubles  rate %.5f  retention %s  top %s"
              % (tag, len(body_pages), tot_p, tot_d, tot_d / float(tot_p),
                 out["body"][tag]["retention"], by.most_common(4)))

    # ---- the two pages whose plaintext and key are both known
    for page, (kw, sign, inter) in SOLVED.items():
        key = gp.keyword_to_indices(kw)
        plain, plain_idx = lc.vigenere_decrypt(pages[page], kw, sign=sign, interrupters=inter)
        ct_idx = [gp.RUNE_TO_IDX[ch] for ch in pages[page] if ch in gp.RUNE_TO_IDX
                  and not (inter and ch == gp.INTERRUPTER)]
        # reconstruction: does pure addition reproduce the ciphertext rune for rune?
        recon = [(plain_idx[i] - sign * key[i % len(key)]) % N for i in range(len(plain_idx))]
        exact = sum(1 for i in range(len(ct_idx)) if ct_idx[i] == recon[i])
        c = census(pages[page], gp.INTERRUPTER if inter else None)
        # how many chances the filter had: candidate repeats under the reconstructed stream
        cand = sum(1 for i in range(1, len(recon)) if recon[i] == recon[i - 1])
        out["pages"][str(page)] = dict(key=kw, key_len=len(key), method="vigenere subtract", n=len(ct_idx),
                                      pairs=c["pairs"], doubles=c["doubles"], by_rune=c["by_rune"],
                                      rate=round(c["doubles"] / float(c["pairs"]), 5) if c["pairs"] else None,
                                      retention=retain(c["doubles"], c["pairs"]),
                                      expected_uniform=round(c["pairs"] / float(N), 2),
                                      reconstruct_exact=exact, reconstruct_of=len(ct_idx),
                                      candidate_repeats=cand)
        print("page %-2d %-13s n=%3d pairs=%3d doubles=%2d rate=%s retention=%s  expected %.2f  "
              "reconstruct %d/%d  candidate repeats %d"
              % (page, kw, len(ct_idx), c["pairs"], c["doubles"],
                 out["pages"][str(page)]["rate"], out["pages"][str(page)]["retention"],
                 out["pages"][str(page)]["expected_uniform"], exact, len(ct_idx), cand))

    # ---- atbash pages: a bijection, so their doubles are the plaintext's own
    for page in (1, 5, 6):
        c = census(pages[page], None)
        out["pages"][str(page)] = dict(method="atbash/plain", pairs=c["pairs"], doubles=c["doubles"],
                                       by_rune=c["by_rune"], retention=retain(c["doubles"], c["pairs"]),
                                       expected_uniform=round(c["pairs"] / float(N), 2))
        print("page %-2d bijection   pairs=%3d doubles=%2d expected %.2f (a bijection maps doubles to doubles)"
              % (page, c["pairs"], c["doubles"], c["pairs"] / float(N)))

    json.dump(out, open(OUT, "w"), indent=2, sort_keys=True)
    print("\nwrote", OUT)


if __name__ == "__main__":
    run()


# ---------------------------------------------------------------- part 3: what the null should have been
def part3():
    """The coincidence rate is a *product* of two structures, not a constant 1/29.

    A doublet in an additive ciphertext happens exactly when  dp_i == -dk_i  (mod 29), where dp is the plaintext's
    adjacent difference and dk the keystream's.  The map has measured every deficit against 1/29, which is that
    product with dp assumed uniform.  Real transliterated prose has a concentrated dp, and a periodic or smooth key
    has a concentrated dk, so their product is far below 1/29 with no filter anywhere in the machine.

    So the two known-plaintext additive pages are not just a curiosity: they are the *unfiltered* control, and they
    say what an additive cipher over this book's own text scores before any mechanism is invoked.
    """
    pages = load_pages()
    out = {}

    corpus_pt = []
    for page, (kw, sign, inter) in SOLVED.items():
        _, pidx = lc.vigenere_decrypt(pages[page], kw, sign=sign, interrupters=inter)
        corpus_pt.extend(pidx)
    for page in (1, 5, 6):
        txt = pages[page]
        # a bijection: the ciphertext *is* a relabelling of the plaintext, so its diffs are the text's diffs
        corpus_pt.extend([gp.RUNE_TO_IDX[ch] for ch in txt if ch in gp.RUNE_TO_IDX])
    n = len(corpus_pt)
    dp = Counter((corpus_pt[i] - corpus_pt[i - 1]) % N for i in range(1, n))
    q = {v: c / float(n - 1) for v, c in dp.items()}
    out["dp"] = dict(n=n, distinct=len(dp), top=dp.most_common(6),
                     p_zero=round(q.get(0, 0.0), 5), p_top6=round(sum(c for _, c in dp.most_common(6)) / float(n - 1), 4))
    print("text: %d runes, %d distinct adjacent differences, p(dp=0)=%.5f, top-6 covers %.1f %%"
          % (n, len(dp), q.get(0, 0.0), 100 * out["dp"]["p_top6"]))

    def rate_for(stream, label):
        """encipher the book's own prose with this stream and count doublets - the matched null"""
        m = len(stream)
        ct = [(corpus_pt[i] + stream[i]) % N for i in range(m)]
        d = sum(1 for i in range(1, m) if ct[i] == ct[i - 1])
        dk = Counter((stream[i] - stream[i - 1]) % N for i in range(1, m))
        r = {v: c / float(m - 1) for v, c in dk.items()}
        pred = sum(q.get(-v % N, 0.0) * r[v] for v in r)
        out[label] = dict(pairs=m - 1, doubles=d, rate=round(d / float(m - 1), 5),
                          dk_distinct=len(dk), predicted=round(pred, 5))
        print("  %-22s %5d pairs  %4d doubles  rate %.5f  dk distinct %2d  paper-prediction %.5f"
              % (label, m - 1, d, d / float(m - 1), len(dk), pred))
        return out[label]

    import random
    rng = random.Random(3301)
    m = min(n, 2400)
    streams = {
        "uniform OTP": [rng.randrange(N) for _ in range(m)],
        "periodic DIVINITY": [gp.keyword_to_indices("DIVINITY")[i % 8] for i in range(m)],
        "periodic CIRCUMF": [gp.keyword_to_indices("CIRCUMFERENCE")[i % 13] for i in range(m)],
        "smooth +-1 walk": None,
        "constant-hold (runs)": None,
    }
    walk, cur = [], 0
    for _ in range(m):
        cur = (cur + rng.choice([0, 1, -1])) % N
        walk.append(cur)
    streams["smooth +-1 walk"] = walk
    hold, cur, run = [], 0, 0
    for _ in range(m):
        if run <= 0:
            cur, run = rng.randrange(N), rng.choice([2, 3, 4, 6, 9])
        run -= 1
        hold.append(cur)
    streams["constant-hold (runs)"] = hold
    for label, st in streams.items():
        rate_for(st, label)

    try:
        sys.path.insert(0, HERE)
        import lane_520_families as l520
        fams = {"mt19937": 0, "glibc": 0, "py27": 0, "java": 0}
        for fam, seed in fams.items():
            st = [int(v) for v in l520.family_stream(fam, seed, m)]
            rate_for(st, "generator/" + fam)
    except Exception as exc:  # noqa: BLE001
        print("  generator arms skipped:", exc)

    out["body_observed"] = 0.00678
    json.dump(out, open(os.path.join(HERE, "lane_544_null.json"), "w"), indent=2, sort_keys=True)
    print("\nbody observed 0.00678 - the question is which arm reproduces it without a filter")


if __name__ == "__main__" and "--part3" in sys.argv:
    part3()

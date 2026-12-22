"""R51 I1 part 3: what letter-count spacing does to a word-indexed instrument, by reading.
(L) letter-wise plaintext stream + letter-count spacing (M3L in true order): printed boundaries == true boundaries.
(D) Cicada-digraph plaintext stream + letter-count spacing: printed word k starts at the cumulative LETTER count while the
    true word starts at the cumulative RUNE count; boundaries drift.  Measured on held-out EN text (EN_DIGRAPH twin):
    fraction of printed word starts that coincide with a true word start, as a function of word index from a restart,
    and the fraction of whole printed words that exactly equal a true word (start and end aligned).
-> drift.json"""
import json
import numpy as np
import r51h as H

S = H.plant_sources()
ru_d, ws_d = S["EN_DIGRAPH"]; ru_l, ws_l = S["EN_LETTER"]
Ld = np.diff(np.flatnonzero(np.r_[ws_d, True])); Ll = np.diff(np.flatnonzero(np.r_[ws_l, True]))
assert len(Ld) == len(Ll)
rng = np.random.default_rng(5106)
res = {}
for K in (5, 10, 20, 53, 120):     # words after a restart (53 ~ words per LP2 page)
    hit, whole = [], []
    for _ in range(4000):
        a = int(rng.integers(0, len(Ld) - K - 1))
        true_st = set(np.cumsum(np.r_[0, Ld[a:a + K]]).tolist())
        pst = np.cumsum(np.r_[0, Ll[a:a + K - 1]])
        hit.append(np.mean([p in true_st for p in pst]))
        pend = np.r_[pst[1:], pst[-1] + Ll[a + K - 1]]
        whole.append(np.mean([(s in true_st) and (e in true_st) for s, e in zip(pst, pend)]))
    res["first_%d_words" % K] = {"frac_printed_starts_on_true_start": round(float(np.mean(hit)), 4),
                                 "frac_printed_words_exactly_true": round(float(np.mean(whole)), 4)}
res["rune_per_letter_EN"] = round(len(ru_d) / len(ru_l), 4)
res["words_with_digraph_rune_frac"] = round(float(np.mean(Ld != Ll)), 4)
print(json.dumps(res, indent=1)); json.dump(res, open("drift.json", "w"), indent=1)

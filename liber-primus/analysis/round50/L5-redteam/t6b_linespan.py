"""T6b: are printed words that span a line break (no separator at the line end) really single words, or merges of two
words whose separator was not printed at the line turn? Under 'line turns fall at arbitrary rune positions', a word of
length L spans a turn with probability proportional to L-1 (size-biased). Merges would make spanning words longer still.
Also: fraction of line turns that coincide with a printed word break, LP2 vs LP1 (LP1 lengths are verified rune counts)."""
import json, os
import numpy as np
import l5lib as LL
R = LL.R
d = LL.load(); w = d["word"]; ln = d["line"]; n = len(w)
_, cnt = np.unique(w, return_counts=True)
uw = np.unique(w)
spanning = set(w[1:][(ln[1:] != ln[:-1]) & (w[1:] == w[:-1])])
span_len = np.array([c for u, c in zip(uw, cnt) if u in spanning])
pmf = np.bincount(cnt, minlength=30)[:30].astype(float); sb = pmf * np.maximum(np.arange(30) - 1, 0); sb /= sb.sum()
exp_mean = (np.arange(30) * sb).sum()
rng = np.random.default_rng(1)
sim = np.array([rng.choice(30, size=len(span_len), p=sb).mean() for _ in range(5000)])
out = dict(n_spanning=len(span_len), mean_spanning=float(span_len.mean()), size_biased_expected_mean=float(exp_mean),
           p_longer=float((sim >= span_len.mean()).mean()),
           spanning_hist=np.bincount(span_len, minlength=16)[:16].tolist(),
           expected_hist=(sb[:16] * len(span_len)).round(1).tolist())
lb = ln[1:] != ln[:-1]; wb = w[1:] != w[:-1]
out["LP2_turns"] = int(lb.sum()); out["LP2_turns_at_wordbreak"] = int((lb & wb).sum()); out["LP2_wordbreak_rate_all_gaps"] = float(wb.mean())
# LP1 from rtkd master
mt = open(os.path.join(LL.LP, "data", "sources", "rtkd_master.txt"), encoding="utf-8").read()
txt = open(os.path.join(LL.LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
first = "".join(c for c in txt if c in R)[:40]
runes = 0; brk = []; turn = []; pend_b = False; pend_t = False; started = False
mr = "".join(c for c in mt if c in R); stop = mr.find(first)
for ch in mt:
    if ch in R:
        if runes == stop: break
        if started: brk.append(pend_b); turn.append(pend_t)
        started = True; runes += 1; pend_b = False; pend_t = False
    elif ch in "-.$&%§" or ch.isdigit():
        if ch != "%": pend_b = True
    elif ch in "/\n":
        pend_t = True
brk = np.array(brk); turn = np.array(turn)
out["LP1_turns"] = int(turn.sum()); out["LP1_turns_at_wordbreak"] = int((turn & brk).sum()); out["LP1_wordbreak_rate_all_gaps"] = float(brk.mean())
print(json.dumps(out, indent=1))
json.dump(out, open("t6b_linespan.json", "w"), indent=1)

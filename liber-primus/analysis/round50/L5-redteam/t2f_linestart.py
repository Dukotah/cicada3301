"""T2f: the first rune of each printed line is non-uniform (chi2 81 on 28 df). Hypothesis: typesetting -- a glyph that
does not fit at the end of a full-width line starts the next one, so WIDE glyphs are over-represented at line starts.
Estimate per-rune glyph widths from line composition (full lines have ~constant width) and correlate."""
import json, os
import numpy as np
from scipy.stats import spearmanr, pearsonr, chi2
import l5lib as L
from lp import gematria as gp
R = L.R; N = 29
txt = open(os.path.join(L.LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
pages = [s for s in txt.split("%") if any(c in R for c in s)][:55]
rows, firsts, lasts, nr = [], [], [], []
for s in pages:
    lines = [l for l in s.replace("\n", "/").split("/") if any(c in R for c in l)]
    for li, l in enumerate(lines):
        rr = [R[c] for c in l if c in R]
        v = np.zeros(N + 2); np.add.at(v, rr, 1)
        v[N] = sum(c in "-." for c in l)      # separators
        v[N + 1] = sum(c in "$&§" or c.isdigit() for c in l)
        rows.append(v); firsts.append(rr[0]); lasts.append(rr[-1]); nr.append(len(rr))
X = np.array(rows); nr = np.array(nr); firsts = np.array(firsts); lasts = np.array(lasts)
full = nr >= 19   # treat as full-width lines
w, *_ = np.linalg.lstsq(X[full][:, :N + 1], np.ones(full.sum()), rcond=None)
pred = X[full][:, :N + 1] @ w
hf = np.bincount(firsts, minlength=N); e = len(firsts) / N; zf = (hf - e) / np.sqrt(e)
hl = np.bincount(lasts, minlength=N); zl = (hl - len(lasts) / N) / np.sqrt(len(lasts) / N)
# first rune of lines that FOLLOW a full line vs first rune of page/paragraph-initial lines
out = dict(n_lines=len(nr), n_full=int(full.sum()), resid_sd_of_full_width=float(pred.std()),
           widths_rel={gp.RUNES[i]: round(float(w[i] / w[:N].mean()), 3) for i in range(N)}, sep_width_rel=float(w[N] / w[:N].mean()),
           chi2_first=float(((hf - e) ** 2 / e).sum()), p_first=float(chi2.sf(((hf - e) ** 2 / e).sum(), N - 1)),
           chi2_last=float(((hl - len(lasts) / N) ** 2 / (len(lasts) / N)).sum()),
           spearman_width_vs_firstz=spearmanr(w[:N], zf)[:2], pearson_width_vs_firstz=pearsonr(w[:N], zf)[:2],
           spearman_width_vs_lastz=spearmanr(w[:N], zl)[:2])
# split-half check: widths from even lines, correlation computed on odd lines' first runes
idx = np.arange(len(nr)); ev = full & (idx % 2 == 0); od = (idx % 2 == 1)
w2, *_ = np.linalg.lstsq(X[ev][:, :N + 1], np.ones(ev.sum()), rcond=None)
zo = (np.bincount(firsts[od], minlength=N) - od.sum() / N) / np.sqrt(od.sum() / N)
out["splithalf_spearman"] = spearmanr(w2[:N], zo)[:2]
# does the line-start effect vanish for lines that start a page (no previous line to overflow from)?
print(json.dumps(out, indent=1, default=float))
json.dump(out, open("t2f_linestart.json", "w"), indent=1, default=float)

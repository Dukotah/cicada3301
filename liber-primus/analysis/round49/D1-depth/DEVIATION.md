# DEVIATION 1 — R49-D1 bar (written 2026-12-11, before any real-pair output was read)

PREREG section 5 fixes a family-wise bar on **empirical** p from 200 null draws per length pair. The smallest
empirical p that 200 draws can give is 1/201 = 0.005, while the Bonferroni levels are 0.01/(28 × 8) = 4.5e-5
(sections) and 0.01/(1,485 × 8) = 8.4e-7 (pages). The pre-registered bar can therefore never be met; it was a design
error, caught before the real rows were read (the section run had produced no output yet; the page run was launched
moments earlier and had not been read).

**Replacement bar (one-sided Gaussian tail on each score's z against its own null mean and sd, same Bonferroni
families):** sections flag at z ≥ 3.92 (p = 4.5e-5), pages at z ≥ 4.79 (p = 8.4e-7). The null scores are sums of many
log-odds terms, so a Gaussian tail is a reasonable first approximation, but it is an approximation: any row near the
bar is re-run with 2,000 null draws before anything is said about it. Empirical p values stay in the rows as
descriptive numbers.

# DEVIATION 2 — paired real-data control replaces the uniform null (2026-12-11)

**What was seen first.** The page run (`rows_pages.json`) was read under Deviation 1: max_z reached 12.6 and the
99th percentile was 6.6 across 1,485 pairs, and the top 20 stayed at z 6-15 against EXACT-length uniform nulls
(`recheck_top.json`). Inspection showed no long aligned structure (best diagonal 20 equal runes vs 7.7 expected,
ordinary over ~7e5 diagonals; longest common substring 3 runes). Conclusion: uniform doublet-filtered streams are not
an adequate null for real LP2 pages under this statistic (real pages score higher than uniform streams in general).

**Replacement.** The paired control (`paired_control.py`): every pair (A, B) against (A, reversed B), which keeps
lengths, compositions and LP2's own local statistics and destroys any shared-key alignment. For PAGES this is a
**post-data null** (adopted after seeing the page rows) and is labelled as such. For SECTIONS it is fixed before any
section output was READ: the uniform-null section run was stopped (it had written rows for section 0's 7 pairs to
`rows_sections.json`, which were not read before this deviation was written; the file is kept as-is); sections are scored with the paired
control only (A vs B, A vs reversed B, B vs reversed A), flag if real exceeds both reversed controls by more than the
largest real-minus-reversed gap seen across all 1,485 page pairs for the same model.

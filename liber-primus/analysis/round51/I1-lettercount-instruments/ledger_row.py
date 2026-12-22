"""R51 I1: build ledger_row.json (a list of rows, round49/ledger_rows.py field set). Does NOT touch LEDGER.json."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = "liber-primus/analysis/round51/I1-lettercount-instruments/"
D = json.load(open(os.path.join(HERE, "results.json")))
P, N14 = D["pipeline"], D["null14"]["cells"]
base = dict(round="51/I1-lettercount-instruments", lane="round51/I1-lettercount-instruments", date="2026-12-21")
fx = lambda *n: [R + x for x in n]


def cell(src, rel, t): return P["%s|%s" % (src, rel)][t]


lw_cells = [(s, r) for s in ("EN_LETTER", "KJV_LETTER", "LA_LETTER") for r in ("keyskip1", "keyskip2")]
pp = sum(cell(s, r, "standing|L120")["path_pass"] for s, r in lw_cells)
mins = min(cell(s, r, "standing|L120")["min_pmax"] for s, r in lw_cells)
rows = [
    dict(id="R51-I1-LETTERWISE-REGISTERS", status="measured", threshold_fixed_in_advance=True, **base,
         hypothesis="Letter-wise English and Latin (one Latin letter per GP rune; K,Q->C V->U Z->S; no digraph runes; R50-L3 M3L convention) can be added to panel-R36 in its own format, with a matched-FPR 14-register head screen and a 14-register survivor bar, without inflating the wrong-key tail materially.",
         threshold="PREREG.md: pf_v4_14 at the frozen pf_v4_12 per-relation FPR on identical wrong keys (addendum A1); bar14 = R41 bar of record + Gumbel-bar shift (panel-14 minus panel-12 survivor populations, same run); harness valid iff panel-12 survivor median within 0.15 of R41.",
         positive_control="passed",
         control_detail="12 panel-R36 columns + null reproduced (|dmu| 7e-9); build byte-identical twice (sha a4b0e669...); pf_v4_12 thresholds reproduced split-half 7.412/7.573 vs 7.415/7.441 (attempt 1 at 2^18 FAILED the +-0.15 check, kept on file); survivor median 2.816/2.819 vs R41 2.809/2.828.",
         null="Paired wrong-key survivor null: random bash 4.2 seeds, real LP2 head, %d/%d survivors at L=120 (panel 12/14), ~450 at L=240; beam_v3 panel_max." % (N14["keyskip1|L120"]["n12"], N14["keyskip1|L120"]["n14"]),
         result="panel-R51-14 = panel-R36 + EN_LETTER + LA_LETTER (rho at L240 vs EN_MODERN 0.62, vs LATIN 0.57). pf_v4_14 thresholds 7.590/7.567 (total FPR 8.8e-4). Bar shift +%.2f/+%.2f at L=120 N=1e6 (boot SE ~0.6) -> bar14 %.3f/%.3f; L=240 +%.2f/+%.2f (SE ~1). New registers are argmax on 12%% of wrong-key decodes." % (
             N14["keyskip1|L120"]["N=1e6"]["shift"], N14["keyskip2|L120"]["N=1e6"]["shift"], N14["keyskip1|L120"]["N=1e6"]["bar14"], N14["keyskip2|L120"]["N=1e6"]["bar14"],
             N14["keyskip1|L240"]["N=1e6"]["shift"], N14["keyskip2|L240"]["N=1e6"]["shift"]),
         coverage="Two registers (EN_LETTER from self_reliance+mabinogion, LA_LETTER from latin_218+latin_28233), held-out halves; keyskip1/keyskip2 at L=120/240.",
         not_covered=["free relation", "letter-wise registers of other languages (DE, CY, OE...)", "letter-wise LP1-style prose (LP1 plaintext lacks word spacing in SOLVED-PAGES)", "the S2 C engine (grind27) re-pointed at 14 registers", "bar14 at L=240 rests on ~450 draws"],
         files=fx("PREREG.md", "RESULTS.md", "lw.py", "build_panel14.py", "out_build14.json", "calib_pf14.py", "calib_pf14.json", "frozen_op14.json", "null14.py", "null14_stream.jsonl", "null14.json", "judge.py")),
    dict(id="R51-I1-STANDING-POWER-LETTERWISE", status="measured", threshold_fixed_in_advance=True, **base,
         hypothesis="The standing pipeline (pf_v4_12 -> beam_v3 panel_max under panel-R36 -> R41 survivor12 bar of record) keeps its measured power when the plaintext is letter-wise (R50-L3 M3L), so the MEASURED-CEILING key-family negatives still hold for letter-wise plaintext.",
         threshold="PREREG.md: holds iff path power >= 0.90 and >= stated power - 0.05 on every letter-wise English source; 'margin shrinks' iff median pmax - bar falls by >= 1.0 vs the EN_DIGRAPH twin; 'below bar' iff power < 0.90.",
         positive_control="passed",
         control_detail="EN_DIGRAPH twin plants (same held-out text, digraph map) and R37 reference plants reproduce R37/R41 screen power (0.98-0.99).",
         null="R41 bar of record (survivor12) at N=1e6.",
         result="POWER HOLDS, MARGIN SHRINKS, nothing below its bar. Screen alone (500 plants/cell): pf_v4_12 0.968-0.994 on letter-wise M3L and coin plants. Full path (60 M3L plants/cell): standing %d/360 at L=120 and at L=240 (misses only at the screen), min true-key pmax %.2f vs bar 10.49, median recovery 1.00. Median margin at L=120 6.2-7.7 (letter-wise) vs 8.8-9.0 (digraph twin): -1.3 to -2.6; at L=240 -2.3 to -3.8. With panel-R51-14 + pf_v4_14 + bar14 margins recover +1.1 to +2.9 (L=120) and EN_LETTER/LA_LETTER are argmax on 51-60/60 plants. 100%% of letter-wise true-key pmax >= the Round 19 claim bar 7.6342 (beam 400 proxy for the S2 engine)." % (pp, mins),
         coverage="Sources EN_LETTER, KJV_LETTER (out-of-training-corpus), LA_LETTER, EN_DIGRAPH ref; keyskip1/keyskip2; L=120/240; bash 4.2 LP64/ILP32 keys, R41 run_control protocol.",
         not_covered=["free relation rows (L=240-729)", "direct / matched-null families", "the older R32 screen of the PHP uniform tier", "S2 engine beam 64", "letter-wise text in registers other than English/Latin", "encoders other than M3L and coin"],
         reopens_if="A letter-wise plant family on which the screen or the bar of record fails.",
         files=fx("RESULTS.md", "r51h.py", "screen_power.py", "screen_power.json", "pipeline_power.py", "pipeline_raw.jsonl", "judge.py", "results.json")),
    dict(id="R51-I1-SKELETON-LETTERCOUNT", status="negative", threshold_fixed_in_advance=True, **base,
         hypothesis="C-01 / R8 SKELETON: LP2's printed lengths, read as Latin-letter counts, match a resident corpus text in order.",
         threshold="R46-L1 rule: real best must beat every shuffled-pattern scan (one per text) and reach a plaintext-level match (~100%).",
         positive_control="passed", control_detail="Letter-count in-order plants from pride.txt: W120 20/20, W400 20/20 detected (simplified: no LP2 layout render).",
         null="One shuffled-pattern scan per text (the original statistic).",
         result="Chance level: full 565/2,896 (19.5%%), shuffled max 569 (z 1.45); W400 99 vs 98; W120 40 vs 41 (slack 0). Recorded rune-count result was 584/2,896.",
         coverage="53 texts, 8,206,217 words (R46 glob), windows full/400/120, slack 0/1.",
         not_covered=["texts outside the resident corpus", "the favoured M3L book-scope shuffle (order-based matcher: power 0)", "letter counts with other tokenisation (hyphen/apostrophe) conventions"],
         files=fx("rerun_skeleton.py", "rerun_skeleton.json")),
    dict(id="R51-I1-MULTISET-LETTERCOUNT", status="measured", threshold_fixed_in_advance=True, **base,
         hypothesis="R45-W1-LENGTH-MULTISET (c), the R45/R46 2-length deficit and R49-W1's composition fit change when English reference lengths are counted in Latin letters instead of GP runes.",
         threshold="R45-W1's own M2 statistic and window null (alpha 0.0025); 2-length share percentile against the same windows.",
         positive_control="passed", control_detail="Rule R-A run reproduces R45-W1's recorded min G 122.22 exactly.",
         null="60 random 2,896-word windows per corpus, leave-own-corpus-out (R45-W1).",
         result="Letter counts: min G 29.9 (war.txt), null median 56.6, p 0.86 (rune counts: 122.2, p 0.052). 2-length share: English windows min 12.0%%, median 17.5%%, LP2 15.5%% p 0.14 (rune counts p 0.002). R49-W1 composition: EN_MODERN G 161 vs 305, EN_KJV 228 vs 406, LATIN rejected either way (1,005 / 862).",
         coverage="8 W1 corpora; EN_MODERN/EN_KJV/LATIN panel sources.",
         not_covered=["DE/CY/OE/Greek/Hebrew/Norse letter counts (R46-P1 rejections not re-run)", "W1 LLR order arm (GP-trained) not retrained"],
         files=fx("rerun_multiset.py", "rerun_multiset.json", "rerun_composition.py", "rerun_composition.json")),
    dict(id="R51-I1-PRINTED-LENGTH-INVENTORY", status="audit", threshold_fixed_in_advance=False, **base,
         hypothesis="AUDIT: which ledger rows read LP2's printed word lengths, and what letter-count semantics (R50-L3) does to each.",
         threshold="none (classification + one drift measurement)", positive_control="not applicable",
         result="Word-indexed schedules (R37-C1-U2 U2b, R37-C1-U3, R38-C1 WORDNET/FREQRANK, R39-C1, R38-C2-G3, R47-L2 rows, R41-C1-R14 order caveat): unchanged under letter-wise plaintext with in-order spacing (printed length == rune count of the stream); power 0 under the favoured M3L book-scope shuffle and under digraph plaintext with letter-counted spacing (printed starts on true starts: 47%% after 10 words, 29%% after 53 = chance). Restate as CONDITIONAL on in-order letter-wise spacing. R44-W2A2-7GRAM: vocabulary must become 3-letter letter-wise words (THE in, THAT/WITH/THIS out): conditional, not re-run. R45-IMPORT-R12C1-PLAINHIST: controls should be letter-wise; conditional. R10-L2-MAP R08: compares rune-counted LP1 to letter-counted LP2; mismatched, not re-run. Order statistics (R45-W1-ORDER-SCOPE MI, WORDLEN-GRAMMAR, T6) and position-only rows (R48-M1-WORDSTART, W1 leakage/rune-order, R50-L1) unchanged. Re-runs: R51-I1-SKELETON-LETTERCOUNT, R51-I1-MULTISET-LETTERCOUNT; R49-W2 already redone by R50-L3 P5.",
         coverage="LEDGER.json grep (word-length, skeleton, W1, (b'), arrangement, word-indexed, printed length, R45/R46/R47/R41-W/R37-U2b-U3/R38-C2-G3): 105 hits, ~40 read in full.",
         not_covered=["rows classified by ledger text only (code not inspected) beyond those named", "R44 7-gram, R12C1 bound, R10 R08 and C10 challenge reruns with letter counts"],
         files=fx("RESULTS.md", "drift.py", "drift.json")),
]
json.dump(rows, open(os.path.join(HERE, "ledger_row.json"), "w"), indent=1)
print(len(rows), [r["id"] for r in rows])

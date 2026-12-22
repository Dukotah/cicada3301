"""Assemble results.json and ledger_row.json from the lane's outputs."""
import json
J = lambda f: json.load(open(f))
sim, pr, gof, mg, lm, pdx, reg, ps = (J("sim_results.json"), J("predict_results.json"), J("p1_gof.json"),
    J("p1_merge.json"), J("lenmatch_letters.json"), J("planted_decoder.json"), J("register_check.json"), J("page_shuffle.json"))
res = dict(lane="R50-L3-AUTHORPROGRAM", date="2026-12-21", prereg_sha256=open("prereg.sha256").read().split()[0],
           mechanism_sim=sim, predictions=pr, P1_goodness_of_fit=gof, P1_merge_exploratory=mg,
           P5_lenmatch_letters={k: lm[k] for k in ("K", "q", "control", "total_hits14", "total_expected14")} | dict(n_texts=len(lm["texts"]), words=sum(t["words"] for t in lm["texts"])),
           planted_decoder_known_key=pdx, register_check=reg, page_shuffle_descriptive=ps,
           verdict=dict(solve=False,
               survivor="M3L: per-word reset of the key-skip filter over LETTER-WISE English; printed spaces = the true letter-count lengths, shuffled. Only program inside every 99% band except T7.",
               spacing="Printed lengths are Latin letter counts, not GP rune counts (P1 CONFIRMED 5/5 held-out texts; dLL 54-139 nats).",
               T7="unexplained by all 10 programs (0-1/400 replicates reach 0.380 among those that fit D)."))
json.dump(res, open("results.json", "w"), indent=1)
R = "liber-primus/analysis/round50/L3-authorprogram/"
row = dict(id="R50-L3-AUTHORPROGRAM-JOINTFIT", round="50/L3-authorprogram", lane="round50/L3-authorprogram", date="2026-12-21",
    status="partial-positive (descriptive structure); negative for T7",
    threshold_fixed_in_advance=True,
    hypothesis="A single simple 2013 program (uniform key + filter + spacing step) reproduces LP2's leak rate, doublet placement vs printed gaps, T7, orderless English-like printed lengths and the 2-rune-word deficit jointly.",
    threshold="PREREG.md: a program survives iff LP2 lies inside its central 99% for every statistic (400 replicates); P1 confirmed iff letter-count lengths beat rune-count lengths on >=4/5 held-out texts; P2 |dlogL|>=2; P4 reject iff Poisson p<0.01.",
    positive_control="passed",
    control_detail="Increment simulator vs literal key-skip encoder (60k runes): D 464 vs 499 (expected 502), 100% of doublets on true boundaries in both. Planted WR construction with known key read at 100% rune accuracy (6/6 per cell, letter-wise and digraph LMs). Letter-count length search: 45-word planted run found whole.",
    null="Per-program Monte Carlo (400 reps) on real English windows (moby/pride/war/kjv) with uniform keys; held-out texts for P1.",
    result="10 programs simulated. Only M3L (filter state cleared at every true plaintext word boundary, letter-wise transliteration, printed lengths = shuffled true lengths; zero free parameters) is inside every band except T7 (D 103 [79,137], LP2 at 4.9th pct; f2 0.172, mean len 4.31). Coin/picker/deletion/session programs fit D but need letter-count spacing; per-line and per-punctuation resets fail D (16-21). P1 CONFIRMED 5/5: LP2's printed lengths fit English Latin-letter counts far better than GP rune counts (dLL +54..+139 nats; 2-rune share 15.5% vs letter 16-21% vs rune 23-29%) -- the 2-rune deficit is the letter-count convention, and it differs from LP1, whose printed lengths are rune counts 739/739. P2 dlogL -2.14 (local WR disfavoured). P4 p=0.18 (WR rate not rejected). P5: no 14-run of LP2 letter-count lengths in 126 texts / 12.0M words (0 vs 0.079 expected). T7 = 0.380 reached by 0/400 replicates of every program that fits D (M5: 1/400).",
    coverage="10 generative programs x 11 statistics; 5 held-out texts for P1; 126 library texts for P5.",
    not_covered=["T7 mechanism (none found)", "non-English registers for letter-count spacing", "spacing drawn iid by a PRNG from a letter-count table (indistinguishable from shuffled true lengths here; L1's domain)", "letter-wise register in the beam_v3 panel (proxy LM only)"],
    files=[R + f for f in ("PREREG.md", "RESULTS.md", "results.json", "l3lib.py", "sim.py", "predict.py", "p1_gof.py", "p1_merge.py", "lenmatch_letters.py", "planted_decoder.py", "register_check.py", "page_shuffle.py", "explore.py")])
json.dump(row, open("ledger_row.json", "w"), indent=1)
print("ok")

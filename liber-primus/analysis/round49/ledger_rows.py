"""Round 49: build the ledger rows (ledger_rows.json) and append/refresh them in LEDGER.json (recounting `counts`).

    python ledger_rows.py            # writes ledger_rows.json and merges into ../../LEDGER.json
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, "..", ".."))
R = "liber-primus/analysis/round49/"
DATE = "2026-12-11"


def php_state():
    p = os.path.join(HERE, "T1-orderfree", "php_php_scale_s-1.json")
    if not os.path.exists(p):
        return 0, 0, 0.0
    d = json.load(open(p))
    best = max((c[2] for c in d["candidates"]), default=0.0)
    return len(d["chunks_done"]), d["seeds_decoded"], best


def php_confirm_text():
    p = os.path.join(HERE, "T1-orderfree", "php_confirm_php_scale_s-1.json")
    if not os.path.exists(p):
        return "stage 3 (L=480) not yet run."
    d = json.load(open(p))
    s = "%d screen-passers; %d at L=240 >= 1.35, re-decoded at L=480: " % (d["n_screen_passers"], d["n_ge_1_35"])
    s += ", ".join("seed %d -> %.3f" % (r["seed"], r["ioc480"]) for r in d["rows"]) or "none"
    return s + "; %d flags." % d["flags"]


def texts_state():
    p = os.path.join(HERE, "T1-orderfree", "texts_confirm.json")
    if not os.path.exists(p):
        return None
    return json.load(open(p))


def rows():
    nch, nseeds, best = php_state()
    tx = texts_state()
    ntexts = 99      # LP1_PLAIN, LP_ALL_CIPHER + data/keys(+armada18/19) + kjv.txt, as run_texts.text_list()
    bc = json.load(open(os.path.join(HERE, "T1-orderfree", "bash_confirm.json")))
    bcells = bc["cells"]
    T1 = R + "T1-orderfree/"
    common_t1 = {
        "positive_control": "passed",
        "threshold_fixed_in_advance": True,
    }
    out = [
        dict(id="R49-D1-DEPTH-KEYREUSE", round="49/D1-depth", lane="round49/D1-depth", date=DATE, status="negative",
             threshold_fixed_in_advance=False,
             hypothesis="Two LP2 sections or pages were enciphered from the same keystream (reset, reseed or re-used pad), whatever the generator: the generator-agnostic two-time-pad test.",
             threshold="PREREG.md bar (empirical family-wise p) was unattainable with 200 null draws (DEVIATION 1, before reading); the uniform null then proved inadequate for real pages (DEVIATION 2): pages are judged against a paired real-data control (A,B vs A,reversed B) adopted AFTER the page rows were read (post-data null); sections against the same control fixed before section rows were read.",
             positive_control="passed",
             control_detail="power.json: planted shared-key pairs from held-out corpora, 40 reps per cell. Value-rewrite filter: power 0.93-1.00 at L>=729 in EN_MODERN/LATIN/EN_NOVOWEL/GREEK. Key-skip filter: 0.53 (EN_MODERN) to 1.00 (GREEK) at L=1500, 0.25-0.78 at 729, 0.25-0.72 at 240.",
             null="Paired real-data control: every pair (A,B) vs (A, reversed B) (same lengths, compositions and LP2 statistics; no shared-key alignment possible). Sections additionally: 200 block-shuffled controls (40-rune blocks permuted and reversed) for the one flagged cell.",
             result="Negative. Pages (1,485 pairs x 8 register/filter cells): real and reversed indistinguishable (mean-difference z -1.99..+0.34; real beats reversed in 48-50 % of pairs; reversed maximum larger in 6/8 cells). The uniform-null z of 6-15 on the top pairs is a null failure (best diagonal 20 equal runes vs 7.7 expected, ordinary over ~7e5 diagonals; longest common substring 3). Sections (28 pairs): one cell over the page-derived gap bar (5-6 LATIN|rewrite, 1.733 vs 1.496), p = 0.010 against 200 block-shuffled controls (control max 8.21 > real 7.08), ~2 expected among 224 cells. Measured: the plaintext-difference stream carries 0.012-0.083 nats/rune in GP runes, so key-skip depth (alignment changes every ~15 runes) is near-unrecoverable at page length.",
             coverage="All 28 section pairs and 1,485 page pairs of the 55 unsolved pages, local alignment (any start), 4 registers x {key-skip g=0.034, value-rewrite g=0.002}.",
             not_covered=["key-skip depth at page length (no power by construction)", "keyskip2 desync", "line/paragraph scope", "LP2 vs LP1 or other Cicada ciphertexts", "bigram/trigram difference emissions", "a 2,000-draw paired null at section length"],
             three_conditionals=dict(key_space="any keystream (generator-agnostic), shared by two segments", transition_model="shared key index; independent key-skip (gap 0.034) or no-desync value-rewrite (gap 0.002); local alignment", adjudicator_register="unigram plaintext-difference tables of EN_MODERN, LATIN, EN_NOVOWEL, GREEK"),
             evidence=[R + "D1-depth/PREREG.md", R + "D1-depth/DEVIATION.md", R + "D1-depth/RESULTS.md", R + "D1-depth/power.json", R + "D1-depth/rows_pages.json", R + "D1-depth/recheck_top.json", R + "D1-depth/paired_control.json", R + "D1-depth/sections_paired.json", R + "D1-depth/recheck_s56.json"],
             reproduce="cd liber-primus/analysis/round49/D1-depth; python power.py 40 && python run_real.py pages && python recheck_top.py && python paired_control.py && python sections_paired.py && python recheck_s56.py",
             reopens_if="A paired-controlled pair beats 2,000 block-shuffled controls with an aligned stretch that two-stream crib reading turns into language; or depth is tested under keyskip2 / at line scope / against LP1.",
             notes="Lesson for future pairwise lanes: uniform doublet-filtered streams are not an adequate null on real LP2 pages; use a paired real-data control."),
        dict(id="R49-T1-ORDERFREE-INSTRUMENT", round="49/T1-orderfree", lane="round49/T1-orderfree", date=DATE, status="measured",
             threshold_fixed_in_advance=True,
             hypothesis="AUDIT (doctrine R1): the standing pipeline (pf_v4 24-rune ordered head screen, beam_v3 LM-driven skips, panel-R36 ordered trigrams) is blind to a rune-level transposition of the plaintext and to a monoalphabetic layer; an IoC-of-decode recognizer with self-consistent skip decoding is not.",
             threshold="aim.json (PREREG): power on 10 plants per register x length, ordered vs transposed; wrong-key null on real LP2 heads.",
             positive_control="passed",
             control_detail="Order-free decode (self-consistent skips, beam 8): median IoC*29 1.66-2.47 (L=120), 1.66-2.33 (L=240), all 12 registers, ordered and transposed alike; F-interrupter branch recovers 8/8 interrupter plants (1.65-2.05).",
             null="400 uniform random keys on the real LP2 page/section heads: L=120 mean 1.013 sd 0.062; L=240 mean 1.011 sd 0.033.",
             result="Measured. Panel-R36 z on the TRUE transposed plaintext: 7-12 at L=120 (below the bar of record 9.63-10.46 in most registers) and 10-17 at L=240 (ordered: 19-40). The blind spot is the 24-rune screen and L=120 adjudication, not L=240 panel adjudication. The IoC recognizer separates correct keys by ~20 sd at L=240 and is invariant to transposition and alphabet relabelling.",
             coverage="12 registers x L in {120, 240} x {ordered, transposed}; phi(p) keystream, random offsets and signs, key-skip filter.",
             not_covered=["plaintexts with IoC near 1 (a second long-key layer)", "runs of >= 3 consecutive rejections at one position (~0.5 % of 120-rune windows; decode_fast follows up to 4)"],
             three_conditionals=dict(key_space="instrument audit (no sweep)", transition_model="key-skip, self-consistent skips, <= 2 consecutive rejections, beam 8; optional F-interrupters", adjudicator_register="IoC*29 (register-free) vs panel-R36"),
             evidence=[T1 + "PREREG.md", T1 + "aim.py", T1 + "aim.json", T1 + "t1lib.py", T1 + "RESULTS.md"],
             reproduce="cd liber-primus/analysis/round49/T1-orderfree; python aim.py",
             reopens_if="A construction is shown under which the correct key's decode has IoC near 1."),
        dict(id="R49-T1-ORDERFREE-NUMERIC-KEYWORDS", round="49/T1-orderfree", lane="round49/T1-orderfree", date=DATE, status="negative",
             hypothesis="A Cicada-style numeric keystream (incl. AN END's phi(p)) at any offset 0-24,999, or a Cicada keyword as a periodic key, started at any page/section/paragraph start, decrypts LP2 into ANY natural-language plaintext, including transposed or monoalphabetically re-labelled plaintext and plaintext with F-interrupters.",
             threshold="PREREG.md: stage 1 top 40 per family at L=120; stage 2 re-decode at L=480; flag at IoC*29 >= 1.30.",
             control_detail="aim.json (all 12 registers, ordered and transposed, IoC 1.66-2.47) and the interrupter plants (8/8).",
             null="Identical sweep on 17 uniform random keystreams (sweep_null.json): stage-1 family maxima 1.478-1.612; stage-2 best 1.144.",
             result="Negative. Numeric keyskip1: 51,850,000 decodes, stage-1 max 1.596, stage-2 best 1.111. Numeric + F-interrupters: 51,850,000, stage-1 1.791, stage-2 1.210. Numeric keyskip2: 51,850,000, 1.621 / 1.108; keyskip2 + interrupters: 51,850,000, 1.917 / 1.237 (its own random-key null, keyskip2 + interrupters: stage-1 1.791, stage-2 1.230). Keywords: 77,836 / 1.478 / 1.104; + interrupters 1.552 / 1.160; keyskip2 1.422 / 1.103; keyskip2 + interrupters 1.629 / 1.180. 0 flags in every cell.",
             coverage="17 numeric streams (primes, phi(p), phi(n), naturals, Fibonacci, Lucas, prime gaps, squares, triangular, prime-indexed primes, GP prime cycle, p//2, reversed-digit phi(p), digits of pi, e, sqrt2, phi) mod 29 x offsets 0-24,999; 72 Cicada keywords x every phase; 61 starts (page, section and paragraph starts with >= 480 runes left) x both signs; {keyskip1, keyskip2} x {plain, F-interrupters}.",
             not_covered=["the R48 alternative filter constructions V-DELETE and V-SILENT (all T1 decoders assume output-side key-skip)", "line starts and arbitrary starts", "offsets above 24,999", "key value maps other than v mod 29 (e.g. multipliers)", ">= 3 consecutive rejections"],
             three_conditionals=dict(key_space="17 numeric streams x 25,000 offsets; 72 keywords x all phases; 61 starts x 2 signs", transition_model="key-skip (advance 1 or 2 per rejection) with self-consistent skips (<= 2 consecutive), beam 8; with and without F-interrupters", adjudicator_register="IoC*29 of the decode: register-free, order-free, alphabet-relabelling-free"),
             evidence=[T1 + "PREREG.md", T1 + "run_sweep.py", T1 + "confirm.py", T1 + "sweep_null.json", T1 + "sweep_numeric.json", T1 + "sweep_words.json", T1 + "sweep_numeric_a1i1.json", T1 + "sweep_words_a1i1.json", T1 + "sweep_numeric_a2i0.json", T1 + "sweep_numeric_a2i1.json", T1 + "sweep_words_a2i0.json", T1 + "sweep_words_a2i1.json", T1 + "sweep_null_a2i1.json", T1 + "confirm_null.json", T1 + "confirm_numeric.json", T1 + "confirm_words.json", T1 + "confirm_numeric_a1i1.json", T1 + "confirm_words_a1i1.json", T1 + "confirm_numeric_a1i1+numeric_a2i0+numeric_a2i1.json", T1 + "confirm_words_a1i1+words_a2i0+words_a2i1.json", T1 + "confirm_null_a2i1.json", T1 + "RESULTS.md"],
             reproduce="cd liber-primus/analysis/round49/T1-orderfree; bash pipeline.sh (after python run_sweep.py null|numeric|words)",
             reopens_if="A stage-2 decode at L=480 reaches IoC*29 >= 1.30; a line-start run is completed; a numeric family outside the 17 is proposed.",
             **common_t1),
        dict(id="R49-T1-HASHPHRASE", round="49/T1-orderfree", lane="round49/T1-orderfree", date=DATE, status="negative",
             threshold_fixed_in_advance=False,
             hypothesis="LP2's keystream is a hash-derived stream of a Cicada phrase (any 1-6-word span of the solved English, a line of the R29 key list, or the AN END SHA-512), decoded at offset 0 from a page or section start, into any natural-language plaintext (order- and alphabet-free).",
             threshold="Stage 2 at L=480, bar IoC*29 >= 1.30 (PREREG body). Disclosed in Addendum A: the T1d stage-1 and a first stage-2 output (which wrongly included a 76-rune start) were read before the addendum was written, so the bar is not fixed in advance of the data.",
             positive_control="passed",
             control_detail="Instrument plants (aim.json); the hash/expander/reduction code paths are deterministic transcriptions (hashlib).",
             null="Random-key nulls on the same heads (aim.json, sweep_null.json); for the 76-rune page 54 start, 338,304 random keys per sign (short_page_null.json): max 1.74 / 1.72.",
             result="Negative. 37,890,048 decodes (14,096 phrase forms x 24 hash/expander/reduction cells x 56 starts x 2 signs); stage-1 cell maxima 1.482-1.621; stage-2 best over full 480-rune windows 1.128; 0 flags. The 130 short-window rows at start 12,880 (max 1.679) sit below their own random-key null max (1.74).",
             coverage="md5/sha1/sha256/sha512 x chain/ctr expanders x byte%29 / (byte*29)>>8 / nibble reductions; phrase forms as written, no spaces, lower case.",
             not_covered=["V-DELETE / V-SILENT constructions", "HMAC, PBKDF2 and other KDFs (R16-KDF lane)", "salts", "offsets other than 0", "phrases outside the three sources", "keyskip2 and interrupters for this family"],
             three_conditionals=dict(key_space="14,096 phrase forms x 24 derivations x 56 starts x 2 signs, offset 0", transition_model="key-skip, self-consistent skips, beam 8", adjudicator_register="IoC*29 (register-free, order-free)"),
             evidence=[T1 + "hashphrase.py", T1 + "sweep_hashphrase.json", T1 + "confirm_hash.py", T1 + "confirm_hashphrase.json", T1 + "short_page_null.json", T1 + "PREREG.md"],
             reproduce="cd liber-primus/analysis/round49/T1-orderfree; python hashphrase.py && python confirm_hash.py",
             reopens_if="A KDF, salt or offset outside the sweep is proposed; a stage-2 decode reaches 1.30."),
        dict(id="R49-T1-PHP-MTRAND-FULL", round="49/T1-orderfree", lane="round49/T1-orderfree", date=DATE,
             status="negative" if nch == 256 else "partially-run",
             threshold_fixed_in_advance=True,
             hypothesis="LP2 is enciphered with PHP 5.x mt_rand(0,28) (legacy twist) from any 32-bit seed, LP2 offset 0, into any natural-language plaintext (order- and alphabet-free).",
             threshold="PREREG Addendum A (before any output): screen IoC >= 1.40 at L=120, every screen-passer re-decoded at L=240; candidates >= 1.35 re-decoded at L=480; flag at L=480 >= 1.30.",
             positive_control="passed",
             control_detail="php_selftest.json: generator identical to round32 php_mt.ks (5 seeds x 4 cells x 700 draws). Fast path: 12/12 transposed plants (one per register) pass the screen (min 1.40, EN_NOVOWEL) and score 1.51-2.37 at L=240.",
             null="Every seed is its own wrong-key draw: screen pass rate 1.4e-5, wrong-key max at L=240 1.245 over 2^20 seeds.",
             result=("Sign -1: %d of 256 chunks of 2^24 seeds (%d seeds) decoded; best screen-passer at L=240 %.3f; %s" % (nch, nseeds, best, php_confirm_text())),
             coverage="PHP legacy twist, mt_rand(0,28) scale reduction, seeds [0, 2^32), sign -1 (sign +1 not run), keyskip1 with up to 4 consecutive rejections.",
             not_covered=["V-DELETE / V-SILENT constructions", "sign +1", "canonical twist", "mt_rand() % 29", "offsets other than 0", "keyskip2"],
             three_conditionals=dict(key_space="PHP legacy-twist mt_rand(0,28), 32-bit seeds, offset 0, sign -1", transition_model="key-skip, self-consistent skips (<= 4 consecutive), beam 4, exit at 60 runes below IoC 1.10", adjudicator_register="IoC*29 (register-free, order-free)"),
             evidence=[T1 + "php_of.py", T1 + "php_selftest.json", T1 + "php_php_scale_s-1.json", T1 + "php_confirm.py", T1 + "php_confirm_php_scale_s-1.json", T1 + "PREREG.md"],
             reproduce="cd liber-primus/analysis/round49/T1-orderfree; python php_of.py selftest && python php_of.py sweep php scale -1 && python php_confirm.py php_php_scale_s-1.json",
             reopens_if="A screen-passer reaches IoC*29 >= 1.30 at L=480; sign +1 or another cell is run."),
        dict(id="R49-T1-BASH-ORDERFREE", round="49/T1-orderfree", lane="round49/T1-orderfree", date="2026-12-12",
             status="negative",
             hypothesis="LP2 is enciphered with the bash 4.2 $RANDOM stream (Park-Miller, repeat-suppressed, %29) from an auto-seed in the 2012-01-01..2014-06-01 orbit, LP2 offset 0, into any natural-language plaintext (order- and alphabet-free), under keyskip1 or keyskip2, either sign.",
             threshold="PREREG.md: every seed decoded at L=120 (no head screen); top 200 per cell re-decoded at L=480; flag at IoC*29 >= 1.30.",
             control_detail="bash_selftest.json: generator byte-identical to round19/G1 gen_bash (4 seeds x 2 ABIs x 200 draws); 12/12 transposed plants (EN_MODERN, LATIN, GREEK, EN_NOVOWEL; both ABIs, both signs, keyskip1/2) recovered through the sweep path.",
             null="bash_confirm.json: 200 uniform random keystreams per cell at L=480 under the same relation: max %.3f-%.3f." % (min(c["null_stage2_max"] for c in bcells), max(c["null_stage2_max"] for c in bcells)),
             result="Negative. %d cells x 77,594,624 seeds = %s decodes; stage-1 cell maxima %.3f-%.3f; stage-2 best %.3f-%.3f (bar 1.30); %d flags. The stage-2 bests sit 0.02-0.05 above the unselected random null, as expected for keys selected on their first 120 runes." % (
                 len(bcells), format(sum(c["seeds_decoded"] for c in bcells), ","), min(c["stage1_max"] for c in bcells), max(c["stage1_max"] for c in bcells),
                 min(c["stage2_best"] for c in bcells), max(c["stage2_best"] for c in bcells), bc["total_flags"]),
             coverage="bash 4.2 $RANDOM, LP64 and ILP32, seeds (tv_sec prefix << 20) | 20 bits for 74 tv_sec prefixes (2012-01-01..2014-06-01), sign -1 and +1, keyskip1 and keyskip2, LP2 offset 0. Extends R35/R36/R37 (sign -1 only, ordered-English screen) to both signs and to transposed/re-lettered plaintext.",
             not_covered=["V-DELETE / V-SILENT constructions", "offsets other than 0", "seeds outside the 2012-2014 orbit", "bash 3.2 / other shells", "F-interrupters for this family", ">= 3 consecutive rejections"],
             three_conditionals=dict(key_space="bash 4.2 $RANDOM, 2 ABIs x 77.6 M orbit seeds x 2 signs, offset 0", transition_model="key-skip advance 1 or 2, self-consistent skips (<= 2 consecutive), beam 8", adjudicator_register="IoC*29 (register-free, order-free)"),
             evidence=[T1 + "bash_of.py", T1 + "bash_selftest.json", T1 + "bash_confirm.py", T1 + "bash_confirm.json"] + [T1 + c["cell"] for c in bcells],
             reproduce="cd liber-primus/analysis/round49/T1-orderfree; python bash_of.py selftest && for abi in LP64 ILP32; do for s in -1 1; do for a in 1 2; do python bash_of.py sweep $abi $s $a; done; done; done && python bash_confirm.py",
             reopens_if="A seed reaches IoC*29 >= 1.30 at L=480; an orbit, offset or construction outside the sweep is proposed.",
             **common_t1),
        dict(id="R49-T1-TEXTS-EVERYOFFSET", round="49/T1-orderfree", lane="round49/T1-orderfree", date="2026-12-12",
             status=("negative" if tx and tx["texts"] == ntexts else "partially-run"),
             hypothesis="LP2's key is a running key taken from a library text (data/keys incl. armada18/19, the KJV, LP1's solved English, the Liber Primus ciphertext itself) at ANY offset, started at the LP2 start or any section start, either sign, decrypting into any natural-language plaintext (order- and alphabet-free).",
             threshold="PREREG.md: top 40 per text at L=120 re-decoded at L=480 from the same start and offset; flag at IoC*29 >= 1.30.",
             control_detail="aim.json instrument plants; plus a built-in positive control: the Liber Primus ciphertext used as a key contains LP2 itself, and at that alignment (offset = start + 180) the sweep returns IoC*29 = 29.0 (decode collapses to one rune). That band (+-16) is masked and the family re-screened so its other alignments are adjudicated.",
             null="Uniform-random-key stage-2 best of the T1a null: 1.144 (confirm_null.json).",
             result=(("%s of %d texts; %s decodes; stage-1 max %.3f; stage-2 best %.3f (bar 1.30); %d flags. Self-match control: IoC 29.0 at the LP2-on-itself alignment." % (
                 tx["texts"], ntexts, format(tx["decodes"], ","), tx["stage1_max"], tx["stage2_best"], tx["total_flags"])) if tx else "not yet confirmed"),
             coverage="Every offset of every text (up to len - 480), keys as GP rune indices via the validated English mapping (campaign18_skip eng_to_idx), starts = LP2 start + 7 section starts, both signs, keyskip1. The standing keytext lanes covered 4 offsets per text (R26-B) and English only.",
             not_covered=["V-DELETE / V-SILENT constructions", "keyskip2 and F-interrupters for this family", "page and paragraph starts", "texts outside the library", "non-English key-text transliterations", "key texts read backwards or with a stride"],
             three_conditionals=dict(key_space="99 texts x every offset x 8 starts x 2 signs", transition_model="key-skip, self-consistent skips (<= 2 consecutive), beam 8", adjudicator_register="IoC*29 (register-free, order-free)"),
             evidence=[T1 + "run_texts.py", T1 + "sweep_texts.json", T1 + "texts_confirm.py", T1 + "texts_confirm.json"],
             reproduce="cd liber-primus/analysis/round49/T1-orderfree; python run_texts.py && python texts_confirm.py",
             reopens_if="A text offset reaches IoC*29 >= 1.30 at L=480; a text outside the library or a non-English transliteration is proposed.",
             **common_t1),
        dict(id="R49-W1-LENORDER-REGISTERS", round="49/W1-lenorder", lane="round49/W1-lenorder", date=DATE, status="measured",
             threshold_fixed_in_advance=False,
             hypothesis="Some panel language's prose carries as little adjacent word-length order as LP2's printed spacing (R45-W1 calibrated its order test on English only).",
             threshold="Not pre-registered; descriptive (model-free MI z vs 400 shuffles, 2,896-word windows).",
             positive_control="passed",
             control_detail="LP1 solved printed lengths: MI z 2.92 at 694 words (about 6.0 scaled to 2,896); every register shows order in most windows.",
             null="Within-window shuffles (400).",
             result="LP2 MI z 0.02. 79 of 80 prose windows (10 registers) show order at z >= 2.7 (medians 7.5-22.8); the one exception is a real Caesar (Latin) window at 0.1. Composition: LP2's length multiset fits EN_MODERN and DE best and LATIN poorly. LP2's spacing is English/German-like in composition with order at the 1-in-80 prose level: consistent with permuted or decoy spacing.",
             coverage="EN_MODERN, EN_KJV, LATIN, OE, DE, CY, GREEK, HEBREW, NORSE, EN_NOVOWEL; 8 windows of 2,896 words each.",
             not_covered=["registers outside the panel", "verse and list genres", "length-as-number readings"],
             three_conditionals=dict(key_space="n/a (statistic on printed word lengths)", transition_model="n/a", adjudicator_register="model-free MI over 8 length classes"),
             evidence=[R + "W1-lenorder/run.py", R + "W1-lenorder/results.json", R + "W1-lenorder/RESULTS.md"],
             reproduce="cd liber-primus/analysis/round49/W1-lenorder; python run.py",
             reopens_if="A natural-language corpus with LP2's composition shows MI z near 0 in most windows."),
        dict(id="R49-W2-LENMATCH-LIBRARY", round="49/W2-lenmatch", lane="round49/W2-lenmatch", date=DATE, status="negative",
             threshold_fixed_in_advance=False,
             hypothesis="LP2's printed word-length sequence is copied in order from a text in the library (as plaintext or as borrowed key-text spacing).",
             threshold="Not pre-registered; exact statistic: any run of >= 14 equal consecutive lengths (chance 0.072 runs over the whole library).",
             positive_control="passed",
             control_detail="control.json: LP1's printed lengths found as one exact 45-word run inside the known A WARNING English embedded in filler text.",
             null="Analytic: q = sum p_l^2 = 0.147 per word; expected 14-runs 0.072 over 106 texts.",
             result="Negative: 0 runs of >= 14 matching lengths in 106 texts (~17.5 M words).",
             coverage="data/keys (incl. armada18/19), data/*.txt, analysis/bookcipher/books, analysis/latin; GP rule R-A tokenisation.",
             not_covered=["texts outside the library", "runs shorter than 14 words", "permuted or decoy spacing (see R49-W1)"],
             three_conditionals=dict(key_space="106 library texts", transition_model="exact in-order runs", adjudicator_register="GP rule R-A word lengths"),
             evidence=[R + "W2-lenmatch/run.py", R + "W2-lenmatch/control.py", R + "W2-lenmatch/control.json", R + "W2-lenmatch/results.json", R + "W2-lenmatch/RESULTS.md"],
             reproduce="cd liber-primus/analysis/round49/W2-lenmatch; python control.py && python run.py",
             reopens_if="A text outside the library is proposed."),
    ]
    return out


def main():
    rs = rows()
    json.dump(rs, open(os.path.join(HERE, "ledger_rows.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    lp = os.path.join(LP, "LEDGER.json")
    L = json.load(open(lp, encoding="utf-8"))
    ids = {r["id"] for r in rs}
    L["entries"] = [e for e in L["entries"] if e["id"] not in ids] + rs
    by = {}
    for e in L["entries"]:
        by[e["status"]] = by.get(e["status"], 0) + 1
    L["counts"] = {"total": len(L["entries"]), "by_status": by}
    with open(lp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(L, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("ledger rows:", len(rs), "total", len(L["entries"]))


if __name__ == "__main__":
    main()

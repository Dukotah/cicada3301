# C23 Five-Tier Blind Running-Key Solver (`challenges/examples/c23_running_key_yao`)

Author: Jason Yao (`@y22t19053`, 2026-12-17)

## 1. Official Sealed Checker Results Across All Five C23 Tiers

Four of the five sealed C23 tiers (**Tier A**, **Tier B**, **Tier D**, and **Tier E**) clear the official `>= 60%` 25-rune positional block finish line (`exit code 2`), and **Tier C** (`V-DELETE` at `p = 0.187`) achieves the first non-zero aligned block entry (`4 / 134`, `exit code 3`, `PARTIAL`):

| Tier | Construction | Key Register | Matched Blocks | Block % | Checker Exit | Canonical Plaintext SHA-256 Prefix |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| **A** | `none` (classical running key) | English | **87 / 131** | **66.41%** | `2` (FINISH-LINE) | `05453bc492746d29...` |
| **B** | `keyskip` (`supp = 0.8074246`) | English | **82 / 122** | **67.21%** | `2` (FINISH-LINE) | `3e3aaca606025f27...` |
| **C** | `delete` (`_strict` + `p = 0.187` V-DELETE) | English | **4 / 134** | **2.99%** | `3` (PARTIAL) | `c6058212204c9a21...` |
| **D** | `keyskip` (`supp = 0.8074246`) | Classical Latin | **94 / 113** | **83.19%** | `2` (FINISH-LINE) | `606c94c8842cdec2...` |
| **E** | `keyskip+interrupters` (`2%` null `ᚠ`) | KJV-register English | **81 / 121** | **66.94%** | `2` (FINISH-LINE) | `b240f569e64e865c...` |

Note on Tier E denominator: `121 = ceil(3025 / 25)` is the printed-rune upper bound (`tierE_plain_runes.txt` has `2968` de-interrupted enciphered runes after removing `57` null `ᚠ` interrupters, so `81 / 119 = 68.07%` against true enciphered blocks).

## 2. Quick Verification & Fresh Re-Run Commands (from Repo Root)

### A. Verify All Five Submitted Sealed Readings
```bash
python challenges/c23_running_key.py --tier A --plaintext challenges/examples/c23_running_key_yao/readings/tierA_plain_runes.txt
python challenges/c23_running_key.py --tier B --plaintext challenges/examples/c23_running_key_yao/readings/tierB_plain_runes.txt
python challenges/c23_running_key.py --tier C --plaintext challenges/examples/c23_running_key_yao/readings/tierC_plain_runes.txt
python challenges/c23_running_key.py --tier D --plaintext challenges/examples/c23_running_key_yao/readings/tierD_plain_runes.txt
python challenges/c23_running_key.py --tier E --plaintext challenges/examples/c23_running_key_yao/readings/tierE_plain_runes.txt
```

### B. Unified One-Command Solver Across All 5 Constructions (`--mode auto`)
`solve_c23.py` automatically detects the construction (`none`, `keyskip`, `vdelete`, `latin`, `interrupter`), compiles the C++17 engines (`g++`, `clang++`, or `cl`), fetches and SHA-256-verifies the zero-overlap public-domain Project Gutenberg model bundle (`c23-models-v2`), and runs process-isolated GPU Dual-Stream rescoring (`roberta-large` + `gpt2-xl`, falling back automatically to pure C++17 `wfst-cpu` if PyTorch is absent):

```bash
python challenges/examples/c23_running_key_yao/solve_c23.py \
  --mode auto \
  --cipher challenges/c23/tierB.txt \
  --out /tmp/tierB_out.txt \
  --out-key /tmp/tierB_key.txt

python challenges/c23_running_key.py --tier B --plaintext /tmp/tierB_out.txt
```

Explicit construction flags (`--mode {none, keyskip, vdelete, latin, interrupter}`) and engine flags (`--engine {auto, full, wfst-cpu, openmp-gpt2}`) are also supported:

```bash
python challenges/examples/c23_running_key_yao/solve_c23.py --mode latin --cipher challenges/c23/tierD.txt --out /tmp/tierD_out.txt
python challenges/examples/c23_running_key_yao/solve_c23.py --mode interrupter --cipher challenges/c23/tierE.txt --out /tmp/tierE_out.txt
python challenges/examples/c23_running_key_yao/solve_c23.py --mode vdelete --cipher challenges/c23/tierC.txt --out /tmp/tierC_out.txt
```

### C. Practice `--dev-tier` Out-of-the-Box Re-Run Check
```bash
python challenges/c23_running_key.py --dev-tier E --seed 7 --out /tmp/devE_7.txt
python challenges/examples/c23_running_key_yao/solve_c23.py --mode auto --cipher /tmp/devE_7.txt --out /tmp/devE_7_read.txt
python challenges/c23_running_key.py --dev-tier E --seed 7 --plaintext /tmp/devE_7_read.txt
```

## 3. Method Summary Across the Five Rungs

1. **Tiers A & B (`none` and `keyskip`): Dual-Engine Lattice Fusion + Dual-Stream Neural Adjudication**:
   - Under `keyskip` (`supp = 0.8074246`), conditioned on candidate plaintext rune `p_t`, any skipped doublet-clash key rune is algebraically determined as `k_bad(t, p_t) = (c_{t-1} - p_t) mod 29`.
   - `c23_wfst_fusion` fuses our 32-core Order-7 packed character/185k-lexicon beam (`openmp_gpt2/`) with our 7-tail-class cross-word Gematria Primus digraph WFST (`wfst_cpu/`), exporting multi-word disagreement islands and close single-slot lattices.
   - `neural_judge/c23_heavy_judge.py` co-mounts frozen `roberta-large` (within-span bidirectional Masked PLL) and frozen `gpt2-xl` (causal dual-stream scoring on both Plaintext `P` and de-skipped 1D-Viterbi segmented Key `K`) in an isolated subprocess.
2. **Tier D (`latin`): Cross-Language Dual-Model (`English-P` / `Classical-Latin-K`) WFST + Slot Lattice Rescoring**:
   - `c23_fint_solver` pairs the English plaintext word/character WFST (`mb_P`) with a dedicated 75-book Classical Latin Project Gutenberg WFST (`mb_K`, `3.71M` words, `237.5k` inflected forms, weighting Order-7 stem/suffix character LMs at `0.66` and word tries at `0.34` to generalize across unseen Latin case/tense endings), followed by bidirectional Order-7 Latin-key + frozen `roberta-large`/`gpt2-xl` English-plaintext slot polishing.
3. **Tier E (`interrupter`): 30-Symbol `F`-Epsilon WFST + Full-Candidate Length-Unbiased Neural Phase-Lock**:
   - `c23_fint_solver` introduces a 30th epsilon symbol (`F_NULL_SYM = 29`) consuming `0` plaintext runes and `0` key runes at non-word-final, non-doublet printed `ᚠ` sites, then re-decodes local 16-word windows `[m - 5 .. m + 11]` in parallel under both `KEEP(t_f)` and `SKIP(t_f)` across every candidate `ᚠ` site in the ciphertext.
   - `c23_fint_aligner.py` scores every `(KEEP, SKIP)` pair without length-division sign bias (fixed word count `W` on `P`; common reference character length `L_ref = 0.5 * (L_keep + L_skip)` on de-skipped `K` with regular `-eth`/`-est` verb morphology), eliminating cumulative `+/- 1` rune block-index drift before running the full Tier-B Dual-Engine + Neural Judge decode.
4. **Tier C (`vdelete`): Subsequence Word-Trie WFST + Vanished Bridge-Word & Dual-LM Ping-Pong**:
   - `vdelete/tierc_subseq_engine.cpp` builds `(full_word w, survivor_bitmask mask)` subsequence tries over `G_MAX = 4` deletion hole states (`0..4` deleted runes per transition), vanished 1-2 rune bridge words (`a, I, of, to, in, it, is, be, ...`), and strict post-deletion clash recovery, iterating with `roberta-large` `<mask>` proposals and `gpt2-xl` restored-sentence rescoring.

## 4. Public-Corpus Provenance & Zero-Overlap Anti-Spoiler Attestation

- **100% Public-Domain Project Gutenberg & Frozen Public Weights Only**:
  - `c23_wfst_en_clean_v2.bin` & `c23_models_en_clean_v2.bin` + `c23_lexicon_homographs_v2.json`: Trained strictly on `150–151` public-domain Project Gutenberg English books (`16.16M` words) plus regular English morphological inflections (`-s, -es, -ed, -ing, -er, -ers, -ly, -eth, -est`) and single alphabetic tokens from frozen `gpt2-medium`.
  - `c23_wfst_latin_clean_v2.bin`: Trained strictly on `75` public-domain Project Gutenberg Classical & Late Latin eBooks (`3.71M` words; all Virgil / *Aeneid* editions excluded).
  - Neural rescorers use strictly frozen public HuggingFace weights (`roberta-large`, `gpt2-xl`, `gpt2-medium`) with zero fine-tuning and zero source prompting.
- **Programmatically Verified `0 / 0` 15-Word Shingle Overlap**:
  - Every training text has Project Gutenberg headers and footers stripped independently and is scrubbed at stride-1 sentence granularity against all four forbidden sets: `_heavy.DEV_ENGLISH` (`0` overlaps), `DEV_LATIN` (`virgil_aeneid_latin.txt`, `0` overlaps), `DEV_KJV` (`data/kjv.txt`, `0` overlaps), and `liber-primus/SOLVED-PAGES.json` (`0` overlaps).
- **Zero Private Corpora & Zero Fragment Lookup**:
  - Contains zero non-Gutenberg or private archive texts. Zero web searches or corpus lookups were performed on any decoded sealed fragment.

## 5. Directory Layout

- `solve_c23.py` — Unified 5-tier cross-platform build, auto-classification, and decode CLI.
- `wfst_cpu/` — C++17 Bidirectional Weight-Pushed WFST, Dual-Engine Lattice Fusion, and `F`-Epsilon / Cross-Language Latin WFST (`c23_model.hpp`, `c23_k_engine.hpp`, `c23_wfst_beam.hpp`, `c23_wfst_rev.hpp`, `c23_polish.hpp`, `c23_wfst_helpers.hpp`, `c23_fint_wfst.hpp`, `build_lm.cpp`, `c23_solver.cpp`, `c23_wfst_fusion.cpp`, `c23_fint_solver.cpp`, `train_files.txt`).
- `openmp_gpt2/` — Multi-core C++17 OpenMP Order-7 character/word beam, zero-overlap model builder, and SHA-256 verified `c23-models-v2` downloader (`fetch_models.py`, `build_openmp_models.py`, `c23_turbo_32core.cpp`, `c23_pingpong_polish.cpp`, `c23_full_pipeline.py`, and headers).
- `neural_judge/` — Process-isolated `roberta-large` + `gpt2-xl` Dual-Stream Judge and length-unbiased full-candidate `F`-interrupter phase-lock aligner (`c23_heavy_judge.py`, `c23_fint_aligner.py`, `run_judge_cli.py`).
- `vdelete/` — Tier-C `V-DELETE` (`p = 0.187`) C++17 subsequence WFST and restored-sentence neural Ping-Pong (`tierc_subseq_engine.cpp`, `tierc_p_subseq.hpp`, `tierc_joint_fwd.hpp`, `tierc_joint_rev.hpp`, `tierc_local_strict.hpp`, `tierc_neural_pingpong.py`, `tierc_mlm_proposer.py`, `tierc_island_helper.py`).
- `readings/` — Official checker-verified runic plaintexts and recovered key transcripts for all five sealed tiers (`tierA..tierE_plain_runes.txt` and `tierA..tierE_key_and_transcript.txt`).

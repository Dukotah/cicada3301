# C23 Blind Running-Key & Keyskip Solver (`challenges/examples/c23_running_key_yao`)

Author: Jason Yao (2026-12-16)

## 1. Official Checker Results

Both **Tier A** (`none`, qualifier) and **Tier B** (`keyskip` at `EXACT_SUPP = 0.8074246`, headline filtered rung) cross the `>= 60%` 25-rune block finish line (`exit code 2`):

- **Sealed Tier B (`challenges/c23/tierB.txt`, `keyskip`, Headline Prize)**:
  - **Pure-Repo CPU Bidirectional WFST (`wfst_cpu/`, zero GPU, zero external downloads)**: **`76 / 122` blocks (`62.30%`, `exit code 2`)** committed reading (`74 / 122 = 60.66%`, `exit code 2` one-command deterministic clean build in ~25s + ~46s decode strictly from the repository's 61 non-dev prose files, `< 585 MB` RAM) vs in-house baseline `16 / 122 (13.1%)`.
  - **Multi-Core OpenMP + Zero-Shot Frozen `gpt2-medium` Ping-Pong (`openmp_gpt2/`)**: **`75 / 122` blocks (`61.48%`, `exit code 2`)**, reconstructing 102 skipped doublet-clash key runes (`701 / 705` dictionary words, ~53s runtime).
- **Sealed Tier A (`challenges/c23/tierA.txt`, `none`, Qualifier)**:
  - **Multi-Core OpenMP + Zero-Shot Frozen `gpt2-medium` Ping-Pong (`openmp_gpt2/`)**: **`87 / 131` blocks (`66.41%`, `exit code 2`)** vs in-house baseline `33 / 131 (25.2%)` (`833 / 841` dictionary words, ~18s runtime).
- **Out-of-Sample Generalization on Untouched Blind Holdout Seeds (`seeds 29, 53, 97`)**:
  - `--dev-tier A` (`seeds 29, 53, 97`): `115/140 (82.14%)`, `111/127 (87.40%)`, `88/109 (80.73%)` -> **mean `83.42%`** (positional rune accuracy `95.5%–97.8%`).
  - `--dev-tier B` (`seeds 29, 53, 97`): `111/132 (84.09%)`, `106/137 (77.37%)`, `100/128 (78.12%)` -> **mean `79.86%`** (positional rune accuracy `94.3%–97.2%`).
- **Practice `--dev-tier` Benchmarks (`wfst_cpu/` pure-repo CPU WFST)**:
  - `--dev-tier A`: `seed 7` `93/109 (85.32%)`, `seed 11` `124/132 (93.94%)`.
  - `--dev-tier B`: `seed 7` `91/130 (70.00%)`, `seed 11` `87/113 (76.99%)`.

## 2. Quick Reproduce Commands (from Repo Root)

### A. Verify Submitted Sealed Readings Immediately
```bash
python challenges/c23_running_key.py --tier A --plaintext challenges/examples/c23_running_key_yao/readings/tierA_plain_runes.txt
python challenges/c23_running_key.py --tier B --plaintext challenges/examples/c23_running_key_yao/readings/tierB_plain_runes.txt
python challenges/c23_running_key.py --tier B --plaintext challenges/examples/c23_running_key_yao/readings/tierB_openmp_gpt2_plain_runes.txt
```

### B. Mode 1: Pure-CPU Zero-Download WFST Engine (`--engine wfst-cpu`)
Requires only a C++17 compiler (`g++` or `clang++`) and the repository's own texts (`python liber-primus/data/fetch_sources.py`). Needs zero GPU, zero HuggingFace packages, and zero external downloads:
```bash
python challenges/examples/c23_running_key_yao/solve_c23.py \
  --engine wfst-cpu --mode keyskip \
  --cipher challenges/c23/tierB.txt \
  --out /tmp/tierB_wfst.txt --out-key /tmp/tierB_wfst_key.txt

python challenges/c23_running_key.py --tier B --plaintext /tmp/tierB_wfst.txt
```

### C. Mode 2: Multi-Core OpenMP + Frozen `gpt2-medium` Ping-Pong (`--engine openmp-gpt2`)
Requires a C++17 OpenMP compiler plus Python `numpy`, `torch`, and `transformers`. Automatically fetches and SHA-256-verifies the public-domain 97-book Gutenberg model bundle from GitHub Release `c23-models-v1` (or rebuilds locally via `--build-models-locally`):
```bash
python challenges/examples/c23_running_key_yao/solve_c23.py \
  --engine openmp-gpt2 --mode none \
  --cipher challenges/c23/tierA.txt \
  --out /tmp/tierA_omp.txt --out-key /tmp/tierA_omp_key.txt

python challenges/examples/c23_running_key_yao/solve_c23.py \
  --engine openmp-gpt2 --mode keyskip \
  --cipher challenges/c23/tierB.txt \
  --out /tmp/tierB_omp.txt --out-key /tmp/tierB_omp_key.txt
```

## 3. Method Summary

1. **Exact Algebraic Reconstruction of Skipped `keyskip` Clash Runes**:
   Under `c_t = (p_t + k_j) mod 29` with doublet suppression `supp = 0.8074246`, a key rune `k_j` is skipped if and only if `(p_t + k_j) mod 29 == c_{t-1}` and the filter coin fires. Consequently, conditioned on candidate plaintext rune `p_t`, the unprinted skipped key rune is deterministically fixed to `k_bad(t, p_t) = (c_{t-1} - p_t) mod 29`! Scoring `(k_bad, k_acc)` in forward sweeps and `(k_acc, k_bad)` in reverse sweeps across `0, 1, 2` skips with exact log-weights `log(supp)` and `log(1 - supp)` reconnects broken key words across every doublet skip.
2. **0-Mismatch Cross-Word GP Digraph FST & Log-Sum Weight-Pushed Dual Tries (`wfst_cpu/`)**:
   Because the key stream is unspaced letters tokenized greedily into Gematria Primus runes, a word ending in `{t, e, n, o, a, i}` followed by a word starting with `{h, o, g, e, a}` fuses across the word boundary into a single digraph rune (`TH, EO, NG, OE, AE, IA, EA`). `wfst_cpu` tracks all 7 forward tail classes (`N_TAIL = 7`) and 6 reverse head classes (`N_RTAIL = 6`) as an exact finite-state transducer over log-sum weight-pushed (`Z(child) - Z(parent)`) word tries, coupled with `light_edit`-aware Interpolated Kneser-Ney bigrams, damped Jelinek-Mercer trigrams (`lam <= 0.26` so `light_edit` drops/swaps are never over-penalized), unsupervised isolated `P`/`K` document Cache-LMs, consensus OOV proper-name discovery, and bilateral island arbitration.
3. **185k Inflected Lexicon + Order-7 Packed Character LMs + `GPU <-> C++17` Keyskip Ping-Pong (`openmp_gpt2/`)**:
   Combines forward/backward Order-7 bit-packed character beams (with exact stationary lower-order prefix marginals and forbidden unmerged greedy-digraph constraints on `K`), bidirectional word-lattice + 145k 22-letter key-trie belief propagation, 1-edit cross-document proper-name consensus, and 3 cycles of zero-shot frozen `gpt2-medium` 40-word dual-stream (`P` and de-skipped `K`) 1-word and 2-word pair priors fed back into C++17 `keyskip` re-alignment.

## 4. Language Model Provenance & Anti-Spoiler Attestation

- **`wfst_cpu/`**: Trained strictly on 61 prose files already inside this repository (`wfst_cpu/train_files.txt`), excluding all `_heavy.DEV_ENGLISH`, `DEV_LATIN`, `DEV_KJV`, and Liber Primus files.
- **`openmp_gpt2/`**: Trained strictly on 97 public-domain Project Gutenberg books (`56.8M` spaced plaintext tokens, `45.2M` unspaced key runes, programmatically verified 0 15-word shingle overlap against `_heavy.DEV_ENGLISH`), regular English morphological inflections, and zero-shot frozen public `gpt2-medium` (`local_files_only` with automatic HuggingFace fallback; zero fine-tuning, zero source-specific prompting).
- **Anti-Spoiler Compliance**: Zero web searches and zero corpus searches were performed on any decoded `tierA` or `tierB` fragment. Neither plaintext source nor key source of any sealed tier was looked up or fed back into any lexicon or model.

## 5. Directory Layout

- `solve_c23.py` — Unified cross-platform build & decode CLI (`--engine wfst-cpu` and `--engine openmp-gpt2`).
- `wfst_cpu/` — Zero-dependency pure-C++17 Bidirectional Weight-Pushed Dual-Trie WFST engine (`c23_model.hpp`, `c23_k_engine.hpp`, `c23_wfst_beam.hpp`, `c23_wfst_rev.hpp`, `c23_polish.hpp`, `build_lm.cpp`, `c23_solver.cpp`, `train_files.txt`).
- `openmp_gpt2/` — 32-core C++17 OpenMP + frozen `gpt2-medium` Ping-Pong engine (`c23_model.hpp`, `c23_char_beam.hpp`, `c23_word_beam.hpp`, `c23_oov_synth.hpp`, `c23_polisher.hpp`, `c23_turbo_32core.cpp`, `c23_pingpong_polish.cpp`, `c23_driver.py`, `c23_neural_polish_gpu.py`, `c23_solve_sealed.py`, `c23_branchB_pingpong.py`, `c23_full_pipeline.py`, `fetch_models.py`, `build_openmp_models.py`).
- `readings/` — Recovered runic plaintexts and segmented de-skipped English key transcripts for Sealed Tier A (`87/131 = 66.41%`) and Sealed Tier B (`76/122 = 62.30%` WFST-CPU and `75/122 = 61.48%` OpenMP+GPT-2).

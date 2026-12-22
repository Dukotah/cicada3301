# C23 Blind Running-Key Solver (`c23_running_key_yao`)

Blind running-key, keyskip, F-interrupter, and V-DELETE solver for [Challenge C23](../../c23_running_key.py) (#55).
All decoders operate solely from printed runic ciphertext word/sentence boundaries (`-`, `.`) and zero-overlap public-domain statistical/neural language models (`c23-models-v3`) without referencing `COMMITMENTS.json` or ground-truth source books.

## 1. Crossed Tiers & Important Tier D Audit Notice

| Tier | Construction | Key Register | Sealed Verification Status | Official Checker Result |
| :--- | :--- | :--- | :--- | :--- |
| **Tier A** | `none` | English | **CROSSED** (`readings/tierA_*`) | `87 / 131` (66.4%, exit `2`) |
| **Tier B** | `keyskip` | English | **CROSSED** (`readings/tierB_*`) | `82 / 122` (67.2%, exit `2`) |
| **Tier C** | `delete` (`p = 0.187`) | English | **OPEN** (partial engine in `vdelete/`) | Removed from `readings/` |
| **Tier D** | `keyskip` (`latin`) | Classical Latin | **VOID (v1) / OPEN (v2)** | Removed from `readings/` |
| **Tier E** | `keyskip+interrupters` | KJV English | **OPEN** (WFST engine in `wfst_cpu/`) | Removed from `readings/` |

### Fresh Maintainer Pure-CPU Recheck (`c23-models-v2`)
On fresh pure-CPU re-runs (`solve_c23.py --engine wfst-cpu`) recorded upstream in commit `5ed65f9`:
- **Tier A (`none`)**: `111 / 140` positional 25-rune blocks (`79.3%`, exit `2`)
- **Tier B (`keyskip`)**: `93 / 146` positional 25-rune blocks (`63.7%`, exit `2`)

### Tier D Contamination Audit (`VOID` Notice)
**Important:** An earlier reading (`94 / 113`) for sealed Tier D (v1) **does not count (`VOID`)** and has been withdrawn from `readings/`.
Corpus auditing revealed that the v1 sealed Tier D Latin key text (*Latin Vulgate: Daniel / Prophetia Danielis*, Project Gutenberg `#828`) was inadvertently pulled into the 75-book public Latin training bundle (`c23_wfst_latin_clean_v2.bin`), giving an inflated `0.95` word-pair coverage versus `0.21–0.34` on held-out Classical Latin.
Upstream resealed Tier D as **v2** in commit `a712656`; Tiers C, D (v2), and E remain open targets.
In **`c23-models-v3`**, PG `#828` is physically excluded from `c23_wfst_latin_clean_v3.bin` (`74` clean Latin books, `3,697,105` cleaned words, `0` 15-word shingle overlap against dev/LP/`#828`), and `openmp_gpt2/rebuild_c23_models_v2.py` defaults to `--exclude-gutenberg-ids 828`.
For pure-CPU `wfst-cpu` decodes, `solve_c23.py` compiles `c23_wfst_fusion.cpp` with OpenMP and passes `--skip-export` to bypass unused GPU lattice serialization, eliminating single-core bottlenecks on Latin Tier D.

### Blind Tier D (v2) Re-Evaluation under `c23-models-v3`
Running `solve_c23.py --cipher challenges/c23/tierD.txt --mode auto` against the decontaminated `74`-book Latin WFST (`c23_wfst_latin_clean_v3.bin`) classifies `latin` (`ll_la=-3.5939 > ll_en=-4.1080`) and yields honest below-threshold partial matches:
- **`wfst-cpu` (`127.22s`)**: `64 / 132` blocks (`48.5%`, exit `3` `PARTIAL`).
- **`full` (`WFST + 185k extra lex + roberta-large/gpt2-xl`, `188.18s`)**: `70 / 132` blocks (`53.0%`, exit `3` `PARTIAL`).
Accordingly, Tier D (v2) remains **OPEN** (`< 60%`), and `readings/` contains only Tiers A and B.

## 2. Quick Start

### 2.A Verify Included Sealed Readings (Tiers A & B)
Run the official checker from repository root on the two crossed tiers stored in `readings/`:

```bash
python challenges/c23_running_key.py --tier A --plaintext challenges/examples/c23_running_key_yao/readings/tierA_plain_runes.txt
python challenges/c23_running_key.py --tier B --plaintext challenges/examples/c23_running_key_yao/readings/tierB_plain_runes.txt
```

### 2.B Download Public Weights (`c23-models-v3`) & Decode Blindly
```bash
# 1. Fetch & SHA-256 verify the four public c23-models-v3 assets (dual-mirror failover)
python challenges/examples/c23_running_key_yao/openmp_gpt2/fetch_models.py

# 2. Pure-CPU WFST blind solve (auto-compiles C++17 binaries on first run)
python challenges/examples/c23_running_key_yao/solve_c23.py --cipher <cipher.txt> --engine wfst-cpu --mode auto --out out_plain.txt

# 3. Full OpenMP + GPU Ping-Pong pipeline (Tiers A/B English)
python challenges/examples/c23_running_key_yao/solve_c23.py --cipher <cipher.txt> --engine openmp-gpt2 --mode auto --out out_plain.txt
```

## 3. Solver Engines
- **`wfst_cpu/`**: 32-core C++17 / OpenMP word-WFST + 7-gram character beam + K-stream bigram/trigram trellis + optional F-epsilon interrupter WFST (`c23_fint_solver.cpp`).
- **`openmp_gpt2/`**: Multi-core OpenMP Turbo decoder + homograph lexicon + GPU dual-stream (`roberta-large` masked PLL + `gpt2-xl`) alternating Ping-Pong polisher (`c23_pingpong_helpers.py`, `c23_full_pipeline.py`).
- **`vdelete/`**: Prototype 116-ary `(Gap, Rune)` subsequence WFST + neural Ping-Pong helper for deletion channels (Tier C remains open).
- **`neural_judge/`**: Shared `roberta-large` + `gpt2-xl` dual-stream scorer and variable-length F-interrupter boundary aligner.

## 4. Clean-Room Corpora & Reproducible Manifests (`c23-models-v3`)
All `c23-models-v3` models are trained strictly on public-domain texts verified to have **zero 15-word shingle overlap** against `_heavy.DEV_ENGLISH`, `DEV_LATIN`, `DEV_KJV`, and `liber-primus` solved texts:
- **`openmp_gpt2/gutenberg_english_151.tsv`**: Complete 151-book English manifest (`148` Project Gutenberg rows covering `141` distinct PG IDs + `3` repo-resident 1651 Agrippa texts, `16,160,799` cleaned words, SHA-256 per cleaned text, and model inclusion flag `wfst+openmp` vs `wfst_only` for PG `#1`).
- **`openmp_gpt2/gutenberg_latin_75.tsv`**: Complete 75-book Classical/Vulgate Latin manifest (`75` distinct PG IDs, `3,708,694` cleaned words, with PG `#828` explicitly flagged `VOID_overlap_sealed_tierD_v1` and excluded from `c23_wfst_latin_clean_v3.bin` -> `74` books / `3,697,105` words).
- **`openmp_gpt2/rebuild_c23_models_v2.py`**: Auditable manifest verifier (`--verify-manifests`) and end-to-end clean-room rebuilder (`--out-dir <dir>`, defaulting to `--exclude-gutenberg-ids 828`) that fetches Project Gutenberg texts by ID, scrubs forbidden 15-word shingles, filters pure Latin sentences, and recompiles all four `c23-models-v3` binaries.

```bash
python challenges/examples/c23_running_key_yao/openmp_gpt2/rebuild_c23_models_v2.py --verify-manifests
```

## 5. Directory Layout
- `solve_c23.py`: Unified blind solver CLI (`--engine auto|full|wfst-cpu|openmp-gpt2`, `--mode auto|none|keyskip|latin|interrupter|vdelete`).
- `openmp_gpt2/`: OpenMP/GPU solvers, `fetch_models.py`, `build_openmp_models.py`, `c23_pingpong_helpers.py`, `gutenberg_english_151.tsv`, `gutenberg_latin_75.tsv`, and `rebuild_c23_models_v2.py`.
- `wfst_cpu/`: Pure-CPU C++17 WFST decoders (`c23_solver.cpp`, `c23_fint_solver.cpp`, `build_lm.cpp`).
- `vdelete/`: Prototype V-DELETE subsequence decoder and neural Ping-Pong bridge proposer.
- `neural_judge/`: Dual-stream Transformer judge and F-interrupter aligner.
- `readings/`: Crossed Tier A (`tierA_*`) and Tier B (`tierB_*`) plain runes and key/transcript readings.

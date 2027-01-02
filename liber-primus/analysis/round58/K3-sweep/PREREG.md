# Round 58 Lane K3 — Bounded High-Prior Sweep Across Constructions PREREG

_Frozen 2027-01-02 before any real-key execution._

## Aiming Test
- **Q1 (hit & recognizer):** Any `(construction, family, key, start, offset, sign, rmap)` trial producing `pmax14` exceeding its construction's K4 family-wise bar (`alpha = 0.05` over `T_construction`, and reported against global `T_all`). A hit triggers immediate STOP, independent CPU re-decode at `L = 240, 480, 960`, `CROSSER.md`, and `status: "flagged-for-oracle"`. Power measured in K2 at the **exact** CUDA kernel parameters (`W_gpu`, `L = 240`).
- **Q2 (prior fact):** Same highest-prior bounded families as R51-D1 (`round51/D1-m3l-decoder/PREREG.md`): Cicada numeric streams incl. `phi(primes) = p - 1` (AN END key family), LP1 Vigenère keywords (`DIVINITY`, `FIRFUMFERENFE`, etc.) and constant shifts, and hashed Cicada phrases (`R49-T1d`).
- **Q3 (boundedness — exact R51-D1 grid per construction):**
  - **F1 numeric streams:** 17 `t1lib.numeric_streams` × `{v, v-1}` = 34 streams × 61 LP2 structural starts (`page ∪ sect ∪ para`, `st + 240 <= 12956`) × offsets `[0, 256) ∪ [st, ceil(1.08*st)+256)` (`61,471` start-offset pairs/stream) × signs `±1` × rmaps `{id, atbash}` = **`8,360,056` trials/construction**.
  - **F2 LP1 keys/keywords/shifts:** 72 valid GP words (`run_sweep.word_families()`, both GP and letter-wise, all phases) + constant shifts `0..28` × 61 starts × signs `±1` × `{id, atbash}` = **`325,252` trials/construction**.
  - **F3 hashed Cicada phrases:** `14,096` R49-T1d forms × `{md5, sha1, sha256, sha512}` × `chain` × `{byte%29, (byte*29)>>8}` × `8` starts (`[0] + sect_starts`) × signs `±1` = **`1,804,288` trials/construction**.
  - **Total per construction:** **`10,489,596` unique trials**, each scored across **all 14 `panel-R51-14` registers simultaneously** (`146.85M` register evaluations/construction).
  - Plain `KEYSKIP` is **excluded** (already negative in R51-D1). Only constructions passing K2's Q5 gate (`power >= 0.60` at `L = 240`) run in K3.
  - Note on `V-PREFIX` / `V-NULL` / `V-BACK` / `V-PRODUCT` / `V-INTERVAL`: exact F1 offsets `[0, 256) ∪ [st, ceil(1.08*st)+256)` match R51-D1 verbatim; `V-PREFIX` consumes `~0.935×` keys per printed rune (so `[0, 256)` and `~1.00×` continuous drift overlap `[0.935*st..1.08*st]`, wait — low drift `[0.90*st..st]` outside `[0,256)` is noted in `not_covered`!).
- **Q4 (three conditionals):**
  1. Key space: F1/F2/F3 grids above (`KEYSKIP` not re-run).
  2. Transition model: each surviving construction's exact CUDA decoder at its K2-certified `W_gpu`.
  3. Register: `panel-R51-14` (14 registers, `L = 240`, exact `mu14/sd14`).
- **Q5 (kill condition):** Stop any construction immediately on (a) crosser above K4 bar (re-decode at L=480/960 first!), (b) CUDA/CPU parity drift, (c) K2 power `< 0.60`, or (d) GPU slice preemption / budget limit (checkpoint cleanly and resume next slice!).

## Execution & Checkpointing
- Hardware: RTX 4060 (8 GB VRAM), Zero-MSVC NVRTC (`nvrtc-13.0 sm_89`), isolated sandbox `D:\downloads\Агент\aura_bridge_win\cicada_r58`.
- GPU sharing: strictly obey `gpu-queue` + `aura-bridge status` before every slice; each slice `<= 15 min`, resumable JSON checkpoints with SHA-256 in `K3-sweep/shards/`.
- Doctrine R3 stats persisted per shard/top hit: `pmax14`, `arg14`, `best_non_en_pmax`, `best_non_en_reg`, `ioc_n`, `min_distinct_32`, `compress_ratio`, `ptr_end`.
- Output: one `ledger_row.json` entry per `(family × construction)` in `K3-sweep/ledger_row.json`.

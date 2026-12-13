# RESULTS: Real-LP2 Section-Starts Key-Family Sweep under V-NULL and V-BACK (C9 Constructions)

**Author:** Luxia (陆夏, `zhangkaige1226@gmail.com`, GitHub `eighthball888`)  
**AI collaboration:** Developed with Google Antigravity under the contributor's direction.  
**Pre-registration commit (dated before any real LP2 or surrogate run):** [`0f8f99fa41745bd8e26cdf7cac8e7e19b7288120`](https://github.com/eighthball888/cicada3301/commit/0f8f99fa41745bd8e26cdf7cac8e7e19b7288120) (`2026-12-13T15:29:10Z`, branch `c9-realpage-keyfamilies`).  
**Run provenance:** `PREREG.md` (`sha256 327b544f...`), `c9_screen.c` (`sha256 453472bd...`), `run_c9_realpage.py` (`sha256 085643b9...`) — zero code or parameter modifications between pre-registration and `out/results.json`. Total search runtime: **430.5 s** (`17.25 s` for `V-NULL`, `381.09 s` for `V-BACK`, single-thread C with `-O3 -march=native`).

---

## Verdict: Negative in all 22 register × construction cells, every cell at power = 1.00

- **No hit.**
  - Under **`V-NULL`**, `0/11` registers beat their 5-surrogate null bar (`real - bar` ranges from `-0.0719` to `-0.0242` nats/rune).
  - Under **`V-BACK`**, `2/11` registers (`GREEK` `+0.0295`, `NORSE` `+0.0197`) edged slightly above their 5-surrogate null bar and entered Stage 2 as *candidates* under the pre-registered decision rule. Both fail Stage 2 (`beam_w = 256`) by `1.787` and `1.315` nats/rune below their planted 5th percentiles (`-4.0079` vs `-2.2212`; `-3.9490` vs `-2.6337`) and decode to gibberish.
- **Every register passed its positive-control gate (`22/22`)** before any real LP2 or surrogate stream was read:
  - `V-NULL`: median LCS recovery **`0.992–0.996`** across all 11 registers (gate bar `>= 0.70`).
  - `V-BACK`: median LCS recovery **`1.000`** across all 11 registers (where official `skipdecode` / `beam_v3` read `0/40`).
- **Every negative is maximally powered (`22/22` cells at `power = 1.00`)**, clearing both the `0.80` Armada Doctrine / C16 floor and the `0.50` legacy floor with `20/20` held-out plants strictly above the surrogate null bar in every single `(variant, register)` cell.
- **This closes the two C9 rejection-loop constructions** (`V-NULL`, solved in PR #37 / `R49-C9-VNULL-DECODER`, and `V-BACK`, the open backstep gap in `challenges/c9_rejection_loops.py`) over the exact same `2,202`-key × `8`-section-start × `11`-register grid that Round 48 / PR #28 (`R48-C11-REALPAGE-KEYFAMILIES`, issue #29) covered for `V-DELETE` and `V-SILENT`.

---

## V-NULL (mod 29, exact global 2nd-order Viterbi MAP)

| register | gate (med LCS) | power | null bar | real max | real − bar | best real stage 2 | plant 5th pct | p5 − s2 gap | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| EN_MODERN | 0.996 | 1.00 | −4.0671 | −4.1301 | −0.0630 | −4.1301 | −2.3853 | 1.745 | negative |
| EN_KJV | 0.996 | 1.00 | −4.0782 | −4.1327 | −0.0546 | −4.1327 | −2.5338 | 1.599 | negative |
| LATIN | 0.996 | 1.00 | −4.1381 | −4.1623 | −0.0242 | −4.1623 | −2.4752 | 1.687 | negative |
| OE | 0.996 | 1.00 | −3.9364 | −3.9669 | −0.0305 | −3.9669 | −2.9095 | 1.057 | negative |
| DE | 0.996 | 1.00 | −4.0221 | −4.0569 | −0.0348 | −4.0569 | −2.3543 | 1.703 | negative |
| CY | 0.994 | 1.00 | −4.0606 | −4.1325 | −0.0719 | −4.1325 | −2.5203 | 1.612 | negative |
| EN_HALFVOWEL | 0.992 | 1.00 | −3.9231 | −3.9499 | −0.0269 | −3.9499 | −2.7793 | 1.171 | negative |
| EN_NOVOWEL | 0.994 | 1.00 | −3.8127 | −3.8444 | −0.0317 | −3.8444 | −2.5847 | 1.260 | negative |
| GREEK | 0.996 | 1.00 | −4.1292 | −4.1568 | −0.0276 | −4.1568 | −2.3224 | 1.834 | negative |
| HEBREW | 0.996 | 1.00 | −4.0174 | −4.0495 | −0.0320 | −4.0495 | −2.3361 | 1.713 | negative |
| NORSE | 0.994 | 1.00 | −4.0128 | −4.0531 | −0.0403 | −4.0531 | −2.4353 | 1.618 | negative |

Scores are exact generative log-likelihood per printed rune (nats/rune). Because `vnull_viterbi_decode` performs exact global DP over the sparse null-admissibility DAG with zero beam pruning, Stage 1 and Stage 2 are identical exact optima. The best real decodes fall short of their planted 5th percentiles by **`1.057–1.834` nats/rune**. Independent Stage-2 English word-Bayes scoring (`challenges/examples/c9_vnull_luxia.py`) on the top-2 `EN_MODERN` and `EN_KJV` real screens gives `-7.32` to `-7.14` (noise floor; English plants read `~-4.6` to `-5.2`).

---

## V-BACK (mod 29, backstep-aware beam)

| register | gate (med LCS) | power | null bar | real max | real − bar | best real stage 2 | plant 5th pct | p5 − s2 gap | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| EN_MODERN | 1.000 | 1.00 | −4.0029 | −4.0958 | −0.0928 | −4.0958 | −2.3760 | 1.720 | negative |
| EN_KJV | 1.000 | 1.00 | −4.0389 | −4.0801 | −0.0412 | −4.0801 | −2.4212 | 1.659 | negative |
| LATIN | 1.000 | 1.00 | −4.0823 | −4.1506 | −0.0683 | −4.1506 | −2.5579 | 1.593 | negative |
| OE | 1.000 | 1.00 | −3.8214 | −3.8930 | −0.0716 | −3.8930 | −2.7428 | 1.150 | negative |
| DE | 1.000 | 1.00 | −3.9886 | −4.0376 | −0.0489 | −4.0376 | −2.2897 | 1.748 | negative |
| CY | 1.000 | 1.00 | −4.0214 | −4.0844 | −0.0630 | −4.0844 | −2.8092 | 1.275 | negative |
| EN_HALFVOWEL | 1.000 | 1.00 | −3.8537 | −3.9319 | −0.0783 | −3.9319 | −2.6694 | 1.263 | negative |
| EN_NOVOWEL | 1.000 | 1.00 | −3.7281 | −3.7875 | −0.0594 | −3.7875 | −2.5163 | 1.271 | negative |
| GREEK | 1.000 | 1.00 | −4.0374 | −4.0079 | **+0.0295** | −4.0079 | −2.2212 | 1.787 | candidate → negative |
| HEBREW | 1.000 | 1.00 | −3.9628 | −4.0097 | −0.0468 | −4.0097 | −2.2943 | 1.715 | negative |
| NORSE | 1.000 | 1.00 | −3.9687 | −3.9490 | **+0.0197** | −3.9490 | −2.6337 | 1.315 | candidate → negative |

The best real Stage-2 decodes (`beam_w = 256`) fall short of their planted 5th percentiles by **`1.150–1.787` nats/rune**. Because `V-BACK` backstep branchings only occur on adjacent ciphertext doublets (`~1–2` events per 240-rune window), the Stage-1 beam (`beam_w = 24`) already hits the Stage-2 (`beam_w = 256`) optimum on every inspected alignment. Independent Stage-2 English word-Bayes confirmation on `EN_MODERN` and `EN_KJV` scores `-7.16` to `-6.76` (noise).

### The two V-BACK Stage-1 candidates

| register | key job | section | sign / Atbash | screen (`beam=24`) | stage 2 (`beam=256`) | needed (`p5`) | decode (first 70 transliterated letters) |
|---|---|---|---|---:|---:|---:|---|
| GREEK | `prime_gaps`, offset 60 (job 609) | `s15+9` | `+1` / on | −4.0079 | −4.0079 | ≥ −2.2212 | `EEOJNGIAEOBFXOPYRATHEOJNGWPFOTOEMLIRIHYXENCAGTHGEOROAEAETAEEATHHAWYEAS` |
| NORSE | `ky/pgp/messages/2014-01-onion5-liber-primus.asc:hexnibbles`, offset 0 (job 1666) | `s3` | `+1` / on | −3.9490 | −3.9490 | ≥ −2.6337 | `HBIAANNCTRUBFEATHGDUHARUIHYEAGGJOPSHIAUNMAENGTTSSAEJYCUDITHHEOAETTHFEA` |

- **Neither comes remotely close to the planted 5th percentile:** shortfalls are `1.787` and `1.315` nats/rune (`> 450` and `> 315` total nats over a 240-rune window).
- **Neither reads as language** in Greek, Old Norse, English, or any other register.
- **2 of 22 is below chance expectation:** Under the null, REAL beats all 5 surrogates in a given cell with probability `1/6`, predicting `22 / 6 ≈ 3.67` candidates across 22 cells. Across all 22 cells (descriptive context only, not a pre-registered test), REAL's rank among the 6 streams (`1` = highest) is completely uniform:

| REAL's rank among the 6 streams (1 = top) | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| cells (out of 22) | 2 | 2 | 4 | 5 | 3 | 6 |

---

## Checks & Armada Doctrine (Q1–Q5) Mapping

- **Surrogate doublet law:** The 5 matched soft-0.813 surrogates (`seeds 7301–7305`, identical generator to `round48/C11-realpage-keyfamilies/rpkf.py`) carry `85, 77, 88, 83, 86` doublets over `12,956` runes, matching LP2's `86` doublets.
- **Q1 (hit shape):** Real screen above its 5-surrogate null bar AND Stage-2 decode ≥ planted 5th percentile AND human-readable language (flagged to `HUMAN-ORACLE.md`). Demonstrated on `20` held-out plants per `(variant, register)` = `440` planted controls total (`440/440` detected above null bar).
- **Q2 (instrument prior):** Before PR #37 (`R49-C9-VNULL-DECODER`), the repo's reference beams scored `0/40` on `V-NULL`, and both `skipdecode` and `beam_v3` scored `0/40` on `V-BACK` (`challenges/c9_rejection_loops.py`). Round 48 / PR #28 covered `V-DELETE` and `V-SILENT` over this grid; this sweep closes `V-NULL` and `V-BACK` on the exact same grid.
- **Q3 (finite key space):** `2,202` key jobs (`12 × 61 = 732` numeric streams; `2 × 256 = 512` `p49–51` panel fwd/rev; `958` Cicada-authored keys from `round48/C11-realpage-keyfamilies/inputs/`), all reduced mod 29.
- **Q4 (three conditionals):**
  - **(a) Key space:** `2,202` jobs × `8` canonical LP2 section starts (`s0, s3, s8, s15+9, s23, s27, s33+91, s40`; stream indices `0, 729, 1874, 3612, 5506, 6527, 8051, 9640`) × `240`-rune windows × sign `±1` × Atbash `0/1` (`70,464` alignments/stream; `422,784` across REAL + 5 surrogates).
  - **(b) Transition model:** `c9_screen.c` — exact 2nd-order Viterbi MAP over the sparse `V-NULL` null-admissibility DAG (`max_run = 4`, zero beam pruning); backstep-aware beam for `V-BACK` (`max_back = 3`, `beam_w = 24` Stage 1 / `beam_w = 256` Stage 2). Exact `supp = 0.813` generative transition log-penalties.
  - **(c) Adjudicator registers:** 11 trigram LMs from committed `liber-primus/data/panels/panel-r36.npz` (`EN_MODERN, EN_KJV, LATIN, OE, DE, CY, EN_HALFVOWEL, EN_NOVOWEL, GREEK, HEBREW, NORSE`); `LP1_REAL` excluded as too short for held-out plants.
- **Q5 (power floor):** Pre-registered floor `0.80`; observed power **`1.00` in all 22/22 cells**.

---

## Reproduction from a Fresh Clone

```bash
gcc -O3 -march=native -shared -fPIC \
  -o liber-primus/analysis/round49/C9-realpage-keyfamilies/libc9_screen.so \
  liber-primus/analysis/round49/C9-realpage-keyfamilies/c9_screen.c -lm

python3 liber-primus/analysis/round49/C9-realpage-keyfamilies/run_c9_realpage.py --mode gate
python3 liber-primus/analysis/round49/C9-realpage-keyfamilies/run_c9_realpage.py --mode search
```

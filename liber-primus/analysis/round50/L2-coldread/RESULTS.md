# R50 L2 COLD-READ — results

Anchor-free: no repo .md or prior analysis was read. One process note: the repo `CLAUDE.md` tells round lanes to read `ARMADA-DOCTRINE.md`. I deliberately did not, because the lane brief forbids reading .md files. My PREREG therefore follows the brief's format, not the doctrine's five Aiming-Test answers. Nothing was committed.

## 1. Fresh-eyes read of the 12,956 unsolved runes (pages 0–54 of `krisyotam_runes.txt`)
| Statistic | Value | Reading |
|---|---|---|
| Unigram chi² (df 28) | 26.4; IoC×29 = 0.9999 ± 0.0006 | perfectly flat |
| English running key (predicted) | IoC×29 1.049 (chi² ≈ 600–800) | **excluded (~80σ)** |
| Raw decimal-digit key (predicted) | IoC×29 1.035 (chi² ≈ 476) | excluded |
| Lag-1 equal runes | 86 vs 446.7 expected (0.66%) | the one strong signal |
| — inside words / across word breaks | 0.62% / 0.78% | doublet suppression ignores word, line and sentence breaks |
| — page-to-page dispersion | chi² 58.8 on df 54; gaps geometric (mean 151, sd 142) | one leaky rule, applied evenly through the book |
| Lags 2–6000, differences and sums | max chi² < 75 (lag 1 = 344) | no autokey or key reuse at any fixed lag |
| Lag-1 non-zero differences | chi² 41.4 on df 27 (p≈0.04) | marginal, worth a follow-up |
| Period IoC, periods 1–599 (runes and differences) | max 1.044 / 1.062 | no periodic key |
| Positional unigrams (1-rune words, word-first/last runes) | chi² 27–45 | the key is uniform at word positions too |
| Word lengths | 9.6% one-rune, mean 3.9 | matches the solved pages' own style, so word breaks are real |

Conclusion: an in-place substitution that keeps word, sentence and page structure. The key stream cannot be told apart from uniform at every lag tested, and there is a plaintext-independent filter that removes about 81% of ciphertext doublets.

## 2. Ranked hypotheses (my own probabilities)
1. **H0 — about 50%. OTP-like key from a program (PRNG, hash, or an unpublished source), with a doublet re-roll filter.** Predicts everything measured. It is unbreakable by statistics; only the key source (or the generator plus seed) would open it.
2. **H1 — about 20%. A keystream from a whitened or derived source,** such as a text key passed through a transform, or primes/totients mixed with something else. It is flat and has no fixed lag. The doublet filter is a separate add-on.
3. **H2 — about 12%. Cicada-style math streams** (primes, φ, Fibonacci, π digits…) with resets and F interrupters, like the solved pages. Tested in TEST 3 below.
4. **H3 — about 10%. Something whose own arithmetic leaks about 19% doublets.** For example, doublet checks done in another representation (Latin letters, prime values, bytes). This predicts a specific leak fraction and a specific shape for the non-zero difference distribution. **Untested and the best lead.**
5. **H4 — about 8%. Key reuse or depth at structural restarts, autokey, or a plaintext-coupled doublet rule.** Effectively killed by TESTs 1–2.

## 3. Tests (pre-registered in PREREG.md before any real decryption run)
**TEST 1 — depth/kappa at page, section, paragraph, sentence and line starts and ends.** Null = 200 (or 60) random-cut replicates; bar = null q99.5. Every family is at null. Start-aligned kappa×29: page 1.002 (p 0.50), section 1.088 (p 0.11), paragraph 0.961 (p 0.89), sentence 1.009 (p 0.10), line 1.008 (p 0.05). None reaches q99.5. **NULL.**

**TEST 2 — doublet-mechanism model fit** (40 simulated texts per model, 99% bands on chi², lag-1 rate, within-word rate and across-word rate):
- Compatible: only **uniform key + re-roll with leak q≈0.19**.
- Rejected: plain OTP (rate band 3.0–3.7%), English running key (chi² 591–807), plaintext autokey (chi² 1229–1962), progressive key (rate band 2.0–3.0%), and the "zero-letter" difference ciphers with NG and EA as the zero letter (both predict an across-word rate of ~0–0.3% against the observed 0.78%).

**TEST 3 — mathematical keystreams.**
- Coverage: 26 sequences × 3 operations (c−k, k−c, c·k⁻¹) × {rune stream, lag-1 difference stream, rune stream with an F-interrupter Viterbi decoder} × offsets 0–2999 × resets at the global start, 8 sections and 55 pages.
- Power: 7 of 7 planted controls recovered to the exact plaintext (trigram score −2.21). The real "An End" page (p.55) decodes at **−2.64** under φ(prime) with F interrupters, found blind.
- Real text: best **−3.911** (bar would be −3.60) (page 31, π digits, difference stream); median of per-segment bests −4.03.
- Shuffled null: max = **−3.828**, median −4.036 (112 shuffled segments). The real best sits below the shuffled maximum.
- Bar: max(null max + 0.15, −3.60). **NULL — not a crosser.** The real best does not even clear the absolute floor.

## 4. What it would take to go further
- Make H3 quantitative: simulate candidate encipherment procedures and their natural doublet-leak fraction and lag-1 non-zero difference spectrum, then match against 0.19 and the observed vector (d=9 high at 510, d=17 low at 404). This is cheap (an hour or so), key-agnostic and finite.
- Under H0 or H1, no statistical sweep can work; only a finite external key candidate (a file, hash or page) is worth testing.
- TEST 3 could be extended to two-sequence mixes (k = S1 + S2) and per-word resets. Given the flatness and the 80σ exclusions above, I would rate that low.

Files: `lpload.py`, `english.py`, `stats1-5.py`, `test1_depth.py/.json`, `test2_doublet.py/.json`, `seqs.py`, `fskip_dp.py`, `test3_mathkeys.py`, `test3_{control,real,null}.json`, `make_results.py`, `results.json`, `PREREG.md`, `FRESH-EYES-NOTES.md`.

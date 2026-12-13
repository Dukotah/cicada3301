# C19 build: findings

No disagreement between our committed code and its own spec on any of the six targets. Reference
reimplementation (written from `challenges/c19/specs/` with a different sieve, a different totient/Carmichael
routine and none of our modules) agreed on 6/6 targets at seeds 99, 777 and 12345 (full-size run: 48 N1 configs,
64 keys on each other target; 100 % agreement on exact decrypts and on scores within 1e-6).

So there is **no bug to report in these six rows' decrypt layer**. What did turn up while writing the specs:

1. **R11-N1 `f_totient` is not a totient.** It is `(run - 1) mod 29` for `run > 0`, else 0. The ledger text
   and the script both say "totient(=sum-1)"; that is a label for a proxy, not Euler's phi of the running sum.
   The decrypt is correctly described by the spec (which states the exact expression), but a reader of the row
   would believe "totient of the running sum" was tested and it was not. The row's `coverage` should say so.
   Not a code bug; a naming/coverage issue that can overstate what the negative rules out.
2. **R11-N5's coverage statement vs code.** Eight generators are wired into `GENERATORS` (including
   `lambda_runsum`); the module docstring lists a subset. The spec follows the code. Also, N5 scores the
   *best sign and offset* per generator against a null of the best over the same degrees of freedom, but only the
   keystream and decrypt layer is diffed here, not that max-over-offsets bookkeeping.
3. **R26-C: the decrypt compared is not the one the lane used.** The lane decodes skip-aware (keyskip1/keyskip2)
   and adjudicates through hitfn20 and the panel; the target compares only the plain additive decrypt of the
   prime-family generators (the sieve that PR #39 flagged). The generators agree; the skip-aware path is not
   covered by this target and remains single-implementation.
4. **R44-W2C2 scoring.** Both W2-C2 rows were adjudicated by the panel-R36 `pmax` statistic, which is not
   specified here (the quadgram mean is). A second implementation of the adjudicator is the obvious next target,
   and the highest-value one, because every Round 36+ negative goes through it.
5. **Spec-writing note.** `R44-W2C6-P49-CLASSICAL` adds `s` rather than subtracting a key, so a "Vigenere key" `K`
   corresponds to `s = -K`. The spec says so. A second implementer reading the ledger prose ("Vigenere with
   period k <= 8") would otherwise get every key negated and every decrypt wrong while believing they agreed.
6. **Scope of the W2C6 target.** Only `k <= 3` (the exhaustive part, 157,532 of the candidates less the beamed
   `k = 4..8`). The beam keys depend on a unigram table built from a text half, so they are not a function of the
   key alone; they are not offered as targets.

Process note: the existing `challenges/_sandbox.py` gained one return kind, `"c19"` (a list of
`{"plain_idx", "score"}`); no other behaviour changed.

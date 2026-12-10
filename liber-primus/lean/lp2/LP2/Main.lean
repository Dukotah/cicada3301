/-
  LP2 / Main.lean  --  the two halves of the answer joined.

  `strict_keyskip_cannot_print_corpus` (Corpus.lean, from Filter.lean) says: the strict-filter
  keyskip cipher cannot print LP2 at all, because LP2 contains adjacent equal pairs and that
  cipher cannot produce one -- for any alphabet, any key, any plaintext.

  `any_plaintext_fits_corpus` (below, from Identifiability.lean) says: with a free key stream,
  EVERY plaintext of the right length is compatible with LP2 -- no test that looks only at the
  printed runes can rule one out.

  `enc_key_unique` (Identifiability.lean) adds the symbol-level half of the OTP-class
  statement: for a fixed plaintext symbol exactly one key symbol produces each ciphertext
  symbol, so under a uniform key the ciphertext symbol is uniform whatever the plaintext
  is.  That is why no statistic on the printed runes can prefer one plaintext over another
  -- it is a bijection, not a measurement.

  Together they bound the search from both sides.  What remains recoverable is exactly what the
  construction does NOT leave free: the rejection rule and the structure of the key.  That is
  the only place the 12,956 runes can carry information.
-/
import LP2.Filter
import LP2.Identifiability
import LP2.Corpus
import LP2.Invariants

namespace LP2

theorem corpus_all_lt : corpus.all (fun x => decide (x < 29)) = true := by native_decide

/-- Every printed symbol is a rune index 0..28. -/
theorem corpus_entries_lt : ∀ x ∈ corpus, x < 29 := by
  intro x hx
  exact of_decide_eq_true (List.all_eq_true.mp corpus_all_lt x hx)

/-- Any plaintext of 12,956 runes can be carried onto LP2 by some key stream. -/
theorem any_plaintext_fits_corpus (P : List Nat) (hlen : P.length = 12956)
    (hb : ∀ x ∈ P, x < 29) : ∃ K : List Nat, encList 29 P K = corpus :=
  ⟨keyFor 29 P corpus,
    key_for_plain 29 (by decide) P corpus (by rw [hlen, corpus_len]) hb corpus_entries_lt⟩

#print axioms strict_keyskip_cannot_print_corpus
#print axioms any_plaintext_fits_corpus

-- L1 and L2 are kernel-only: no axioms at all.
#print axioms coincidences_map
#print axioms diff_shift_invariant
#print axioms keyDiff_shift_invariant

-- L2c is a native computation; `Lean.ofReduceBool` is the expected entry.
#print axioms skipVal_shift_29

-- L3: the cipher is a bijection in the key, symbol by symbol.  Kernel only.
#print axioms dec_of_enc
#print axioms enc_key_unique

end LP2

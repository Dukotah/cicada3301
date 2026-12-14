/-
  LP2 / Invariants.lean  --  two statements that were being *measured* and can be *proved*.

  Both are used as premises all over the ledger and neither needs Mathlib:

    * `coincidences_map` -- the index of coincidence depends only on the multiset of
        symbols, so relabelling the alphabet (any injective map on runes) leaves it
        unchanged.  Lane 18 (blind IoC) stands on this; it was tested by planting a
        relabelled corpus and finding it bit-identical, which is a test, not a reason.

    * `diff_shift_invariant` -- adding a constant to every key symbol leaves the
        *difference* of two key symbols unchanged, so the combiner constant cancels in
        the skip predicate.  The audit's step-7 sweep over m = 1..28 for the additive
        combiner constant (244 decodes) was therefore guaranteed to return a null before
        it ran: the constant is not a parameter of the search space, it is a redundancy
        of it.

  Everything here is kernel-checked; `#print axioms` for both is empty.
-/

namespace LP2

/-! ### L1 — the index of coincidence is invariant under relabelling the alphabet -/

/-- How often the symbol `x` occurs in `s`. -/
def cnt (x : Nat) (s : List Nat) : Nat := s.count x

/-- `Σ_v c_v²` over the symbols of `s`: the numerator of the index of coincidence,
    up to the diagonal term.  `coincidences s = Σ_v c_v²`, and IoC is
    `(Σ_v c_v² - n) / (n * (n - 1))`, so this determines IoC completely. -/
def coincidences (s : List Nat) : Nat := (s.map (fun x => cnt x s)).sum

/-- Counting commutes with an injective relabelling. -/
theorem cnt_map_of_injective {f : Nat → Nat} (hf : ∀ a b, f a = f b → a = b) :
    ∀ (s : List Nat) (x : Nat), cnt (f x) (s.map f) = cnt x s := by
  intro s
  induction s with
  | nil => intro x; simp [cnt]
  | cons a t ih =>
    intro x
    have ihx : List.count (f x) (List.map f t) = List.count x t := ih x
    simp only [cnt, List.map_cons, List.count_cons]
    by_cases h : (f a == f x) = true
    · have hfx : f a = f x := beq_iff_eq.mp h
      have hax : a = x := hf _ _ hfx
      rw [if_pos h, if_pos (beq_iff_eq.mpr hax), ihx]
    · have hne : ¬ (a = x) := by
        intro hax
        exact h (by rw [hax]; exact beq_self_eq_true (f x))
      rw [if_neg h, if_neg (by simpa [beq_iff_eq] using hne), ihx]

/-- **L1.** Relabelling the alphabet by an injective map leaves the coincidence count,
    hence the index of coincidence, unchanged.  No statistics on a relabelled corpus can
    see the relabelling: the numbering of the plaintext is not identifiable from IoC, or
    from anything built on symbol counts alone. -/
theorem coincidences_map {f : Nat → Nat} (hf : ∀ a b, f a = f b → a = b) (s : List Nat) :
    coincidences (s.map f) = coincidences s := by
  unfold coincidences
  rw [List.map_map]
  congr 1
  apply List.map_congr_left
  intro x _
  exact cnt_map_of_injective hf s x

/-! ### L2 — the combiner constant cancels in key differences -/

/-- Difference of two key symbols modulo `q`, written with `Nat` subtraction so it stays
    in `Nat`: this is the quantity the skip predicate actually reads. -/
def keyDiff (q a b : Nat) : Nat := (a + q - b) % q

/-- **L2a.** Adding a constant `m` to both key symbols leaves their plain difference
    unchanged.  Unconditional: the truncating subtraction agrees with `omega`'s linear
    reading of `Nat`. -/
theorem diff_shift_invariant (q k1 k2 m : Nat) :
    (k2 + m) + q - (k1 + m) = k2 + q - k1 := by
  omega

/-- **L2b.** The same statement in the form the search space uses, i.e. modulo `q`:
    `keyDiff` is invariant under shifting both key symbols by `m`. -/
theorem keyDiff_shift_invariant (q k1 k2 m : Nat) :
    keyDiff q (k2 + m) (k1 + m) = keyDiff q k2 k1 := by
  unfold keyDiff
  rw [diff_shift_invariant]

/-- The skip predicate of the keyskip construction, as the encoders compute it: recover
    the plaintext symbol from the ciphertext and the *next* key symbol, put the *current*
    key symbol back, and compare against the previous ciphertext symbol.  A legal skip is
    exactly a position where this predicate holds, and it is computed from `(C, K)` only —
    the plaintext never enters. -/
def skipVal (q c kNext kCur : Nat) : Nat := (((c + q - kNext) % q) + kCur) % q


/-- **L2c, exhaustive over the corpus alphabet.**  Shifting every key symbol by `m`
    (mod 29) leaves `skipVal` unchanged, so the combiner constant is not a parameter of
    the construction: a sweep over it re-tests one hypothesis 29 times.  This is the
    finite form of `diff_shift_invariant`, checked over all of `Fin 29⁴` — 707 281
    cases — by `native_decide`, which is a computation rather than a kernel reduction
    and therefore carries `Lean.ofReduceBool`.  Logged as such: the generic-`q`
    statement is queued, not claimed. -/
theorem skipVal_shift_29 (c kNext kCur m : Fin 29) :
    skipVal 29 c.val ((kNext.val + m.val) % 29) ((kCur.val + m.val) % 29)
      = skipVal 29 c.val kNext.val kCur.val := by
  native_decide +revert

end LP2

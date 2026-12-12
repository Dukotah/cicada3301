/-
  LP2 / Filter.lean  --  what the anti-repeat filter can and cannot emit.

  Mechanism-level theorem, no arithmetic assumed: `f` is any combiner taking a plaintext
  symbol and a key symbol to a ciphertext symbol.  The point is that the *strict* filter
  (skip key symbols until the cipher symbol differs from the previous one) can never print
  two adjacent equal symbols, for any alphabet, any key and any plaintext.

  Why this matters for LP2.  The printed corpus contains adjacent equal pairs (upstream
  round48/M1-leak-census: 86 doublets in 12,956 runes; Corpus.lean re-counts them from the
  rune stream itself).  So the strict-filter keyskip construction is not merely "a bad fit"
  -- it is excluded as a matter of combinatorics (`not_in_range` below).  That is exactly
  why round 48 lists three other constructions (deletion, silent symbols, two-layer) as
  admissible: each of them *can* print a doublet.  This file turns that remark into a
  theorem, and Corpus.lean closes the loop on the corpus.
-/

namespace LP2

universe u v w

variable {P : Type u} {K : Type v} {A : Type w}

/-- Emit one cipher symbol: consume key symbols until the result differs from `prev`.
    Returns the printed symbol (if the key lasted) and the unconsumed key tail. -/
def emit [DecidableEq A] (f : P → K → A) (p : P) (prev : Option A) : List K → Option A × List K
  | [] => (none, [])
  | k :: ks => if some (f p k) = prev then emit f p prev ks else (some (f p k), ks)

/-- Adjacency predicate with an inherited previous symbol.  `none` means nothing printed
    yet, so the first symbol is unconstrained; after that every symbol must differ from its
    predecessor. -/
def NoAdjFrom (prev : Option A) : List A → Prop
  | [] => True
  | b :: t => (∀ a, prev = some a → a ≠ b) ∧ NoAdjFrom (some b) t

/-- No two *adjacent* symbols are equal. -/
def NoAdj (l : List A) : Prop := NoAdjFrom none l

/-- The strict filter: encode a whole plaintext with a whole key stream. -/
def go [DecidableEq A] (f : P → K → A) (prev : Option A) : List P → List K → List A
  | [], _ => []
  | p :: ps, ks =>
    match emit f p prev ks with
    | (none, _) => []
    | (some c, rest) => c :: go f (some c) ps rest

/-- Whatever `emit` prints, it differs from the symbol it was told to avoid. -/
theorem emit_ne [DecidableEq A] (f : P → K → A) (p : P) (prev : Option A) (ks : List K)
    (c : A) (rest : List K) (h : emit f p prev ks = (some c, rest)) :
    ∀ a, prev = some a → a ≠ c := by
  induction ks with
  | nil => simp [emit] at h
  | cons k ks ih =>
    rw [emit] at h
    split at h
    · exact ih h
    · rename_i hif
      obtain ⟨hc, -⟩ := Prod.mk.inj h
      have hca : f p k = c := Option.some.inj hc
      intro a ha hcon
      apply hif
      rw [hca, ← hcon]
      exact ha.symm

/-- The whole strict-filter output never contains an adjacent equal pair. -/
theorem go_noAdj [DecidableEq A] (f : P → K → A) (ps : List P) (ks : List K) (prev : Option A) :
    NoAdjFrom prev (go f prev ps ks) := by
  induction ps generalizing ks prev with
  | nil => simp [go, NoAdjFrom]
  | cons p ps ih =>
    rw [go]
    split
    · simp [NoAdjFrom]
    · rename_i c rest h
      exact ⟨emit_ne f p prev ks c rest h, ih rest (some c)⟩

/-- Corollary: a ciphertext with an adjacent equal pair is outside the range of the
    strict-filter keyskip construction, whatever the plaintext and the key. -/
theorem not_in_range [DecidableEq A] (f : P → K → A) (C : List A) (hC : ¬ NoAdj C)
    (ps : List P) (ks : List K) : go f none ps ks ≠ C := by
  intro heq
  exact hC (heq ▸ go_noAdj f ps ks none)

/-! ### Decidable bridge, so a corpus can be checked by computation rather than by trust -/

/-- Executable scan for an adjacent equal pair. -/
def hasDoublet [DecidableEq A] (l : List A) : Bool :=
  (l.zip l.tail).any (fun q => q.1 == q.2)

theorem hasDoublet_iff [DecidableEq A] : ∀ l : List A, hasDoublet l = true ↔ ¬ NoAdj l := by
  intro l
  induction l with
  | nil => simp [hasDoublet, NoAdj, NoAdjFrom]
  | cons x t ih =>
    cases t with
    | nil => simp [hasDoublet, NoAdj, NoAdjFrom]
    | cons y t' =>
      have hA : NoAdj (x :: y :: t') ↔ (x ≠ y ∧ NoAdj (y :: t')) := by simp [NoAdj, NoAdjFrom]
      simp only [hasDoublet, List.tail_cons, List.zip_cons_cons, List.any_cons, Bool.or_eq_true,
        beq_iff_eq]
      constructor
      · rintro (hxy | ht) hcon
        · exact (hA.mp hcon).1 hxy
        · exact ih.mp ht (hA.mp hcon).2
      · intro hcon
        by_cases hxy : x = y
        · exact Or.inl hxy
        · exact Or.inr (ih.mpr fun hno => hcon (hA.mpr ⟨hxy, hno⟩))

end LP2

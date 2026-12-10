/-
  LP2 / Identifiability.lean  --  what a key stream can and cannot tell you.

  LP2's central question is not "which key" but "what kind of structure must the key have
  for the ciphertext to constrain the plaintext at all".  This file states the two halves of
  that answer as theorems over `Nat` modulo `q` (no Mathlib needed, only core Nat lemmas):

    * `dec_enc`            -- the additive cipher round-trips.
    * `key_for_plain`      -- for ANY plaintext and ANY ciphertext of the same length there
                              is a key stream that maps one onto the other
                              (`any_plaintext_fits_corpus` instantiates this on LP2 itself).

  The second is the honest form of "an independent uniform key gives no information": the
  key space is a complete transversal, so no test that looks only at the printed runes can
  rule out a plaintext.  Everything recoverable must come from the part of the construction
  that is NOT free -- the rejection filter, a repeated key, a structured key stream.  That
  is exactly what the lanes are probing, and this file names the premise they rely on.
-/

namespace LP2

/-- Additive enciphering of one symbol. -/
def enc (q : Nat) (p k : Nat) : Nat := (p + k) % q

/-- Additive deciphering of one symbol. -/
def dec (q : Nat) (c k : Nat) : Nat := (c + q - k) % q

/-- Core arithmetic: adding then subtracting a key symbol returns the plaintext. -/
theorem dec_enc {q : Nat} (_hq : 0 < q) {p k : Nat} (hp : p < q) (hk : k < q) :
    dec q (enc q p k) k = p := by
  unfold dec enc
  rcases Nat.lt_or_ge (p + k) q with h | h
  · rw [Nat.mod_eq_of_lt h]
    have h1 : p + k + q - k = p + q := by omega
    rw [h1, Nat.add_mod_right]
    exact Nat.mod_eq_of_lt hp
  · have hlt : p + k < 2 * q := by omega
    rw [Nat.mod_eq_sub_mod h]
    have hin : (p + k - q) % q = p + k - q := Nat.mod_eq_of_lt (by omega)
    rw [hin]
    have h2 : (p + k - q) + q - k = p := by omega
    rw [h2, Nat.mod_eq_of_lt hp]

/-- The key symbol that turns `p` into `c`, and the fact that it really does. -/
theorem enc_keyFor {q : Nat} (hq : 0 < q) {p c : Nat} (hp : p < q) (hc : c < q) :
    enc q p ((c + q - p) % q) = c := by
  unfold enc
  rcases Nat.lt_or_ge c p with hlt | hge
  · have h1 : c + q - p < q := by omega
    rw [Nat.mod_eq_of_lt h1]
    have h2 : p + (c + q - p) = c + q := by omega
    rw [h2, Nat.add_mod_right, Nat.mod_eq_of_lt hc]
  · have h0 : c + q - p = (c - p) + q := by omega
    rw [h0, Nat.add_mod_right]
    have hin : (c - p) % q = c - p := Nat.mod_eq_of_lt (by omega)
    rw [hin]
    have h2 : p + (c - p) = c := by omega
    rw [h2, Nat.mod_eq_of_lt hc]

/-- Given a plaintext symbol and a wanted ciphertext symbol, a key symbol exists. -/
theorem key_for_symbol {q : Nat} (hq : 0 < q) {p c : Nat} (hp : p < q) (hc : c < q) :
    ∃ k, k < q ∧ enc q p k = c :=
  ⟨(c + q - p) % q, Nat.mod_lt _ hq, enc_keyFor hq hp hc⟩

/-- Removing the plaintext symbol from a ciphertext symbol returns the key symbol.  This is
    `dec_enc` read the other way round: the cipher is a bijection in the key. -/
theorem dec_of_enc {q : Nat} (hq : 0 < q) {p k : Nat} (hp : p < q) (hk : k < q) :
    (enc q p k + q - p) % q = k := by
  unfold enc
  rcases Nat.lt_or_ge (p + k) q with h | h
  · rw [Nat.mod_eq_of_lt h]
    have h1 : p + k + q - p = k + q := by omega
    rw [h1, Nat.add_mod_right, Nat.mod_eq_of_lt hk]
  · rw [Nat.mod_eq_sub_mod h]
    have hin : (p + k - q) % q = p + k - q := Nat.mod_eq_of_lt (by omega)
    rw [hin]
    have h2 : p + k - q + q - p = k := by omega
    rw [h2, Nat.mod_eq_of_lt hk]

/-- **L3, discrete form of the OTP-class statement.**  For a fixed plaintext symbol `p`, the
    map from key symbol to ciphertext symbol is a bijection of `ZMod q`: every ciphertext
    symbol is produced by exactly one key symbol, namely `c + q - p mod q`.

    Consequences, both free:

    * under a uniform key symbol the ciphertext symbol is uniform *whatever* `p` is, so no
      statistic computed from the ciphertext alone can see the plaintext;
    * the unique key symbol depends on `(c, p)` only through their difference, which is why
      the key stream is a complete transversal of `P ↦ C` (`key_for_plain` below) and why
      nothing about the message is identifiable without a premise on the key. -/
theorem enc_key_unique {q : Nat} (hq : 0 < q) {p : Nat} (hp : p < q) {c : Nat} (hc : c < q)
    (k : Nat) (hk : k < q) : enc q p k = c ↔ k = (c + q - p) % q := by
  constructor
  · intro h
    subst h
    exact (dec_of_enc hq hp hk).symm
  · intro h
    subst h
    exact enc_keyFor hq hp hc

/-- The key stream that explains `C` given `P`, symbol by symbol. -/
def keyFor (q : Nat) (P C : List Nat) : List Nat :=
  List.zipWith (fun p c => (c + q - p) % q) P C

/-- Additive enciphering of a whole stream. -/
def encList (q : Nat) (P K : List Nat) : List Nat :=
  List.zipWith (fun p k => (p + k) % q) P K

theorem keyFor_length (q : Nat) : ∀ P C : List Nat, (keyFor q P C).length = min P.length C.length
  | [], _ => by simp [keyFor]
  | _ :: _, [] => by simp [keyFor]
  | _ :: ps, _ :: cs => by
    simp only [keyFor, List.zipWith_cons_cons, List.length_cons, List.length_zipWith]
    omega

/-- Any plaintext is compatible with any ciphertext: there is always a key stream that
    produces exactly that ciphertext from exactly that plaintext. -/
theorem key_for_plain (q : Nat) (hq : 0 < q) :
    ∀ (P C : List Nat), P.length = C.length → (∀ x ∈ P, x < q) → (∀ x ∈ C, x < q) →
      encList q P (keyFor q P C) = C
  | [], [], _, _, _ => by simp [encList, keyFor]
  | [], _ :: _, h, _, _ => by simp at h
  | _ :: _, [], h, _, _ => by simp at h
  | p :: ps, c :: cs, h, hP, hC => by
    have hlen : ps.length = cs.length := by simpa using h
    have hp : p < q := hP p (by simp)
    have hc : c < q := hC c (by simp)
    have hps : ∀ x ∈ ps, x < q := fun x hx => hP x (by simp [hx])
    have hcs : ∀ x ∈ cs, x < q := fun x hx => hC x (by simp [hx])
    simp only [encList, keyFor, List.zipWith_cons_cons]
    have hstep : enc q p ((c + q - p) % q) = c := enc_keyFor hq hp hc
    show enc q p ((c + q - p) % q) :: encList q ps (keyFor q ps cs) = c :: cs
    rw [hstep]
    exact congrArg (List.cons c) (key_for_plain q hq ps cs hlen hps hcs)

end LP2

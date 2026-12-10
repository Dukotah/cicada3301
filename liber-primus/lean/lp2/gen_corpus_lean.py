"""Emit LP2/Corpus.lean: the printed rune stream plus the theorems it falsifies."""

HEAD = r'''/-
  LP2 / Corpus.lean  --  the printed rune stream, and the theorem it falsifies.

  The string below is the 55 unsolved pages in book order, 12,956 runes, indices 0..28
  (sha256 of the index bytes 73473a68c3fc4296f16009716d7fee18c9c102173e6e70d090c9494cc5bd9252).
  Nothing here is taken from a wiki: it is the same stream the decoders run on.

  `corpus_has_doublet` is proved by computation (`native_decide`), not by citation, and together
  with `hasDoublet_iff` it closes the chain: the strict-filter keyskip construction cannot
  print this corpus at all.
-/
import LP2.Filter

namespace LP2

def corpusStr : String :=
  "'''

TAIL = r'''"

/-- Rune indices of the printed stream, 0..28. -/
def corpus : List Nat := corpusStr.toList.map (fun c => c.toNat - 97)

/-- How many adjacent equal pairs the stream contains. -/
def doubletCount (l : List Nat) : Nat :=
  ((l.zip l.tail).filter (fun q => q.1 == q.2)).length

#eval corpus.length
#eval doubletCount corpus

theorem corpus_len : corpus.length = 12956 := by native_decide

/-- LP2 does span an adjacent equal pair: proved by reduction over the corpus itself. -/
theorem corpus_has_doublet : hasDoublet corpus = true := by native_decide

theorem corpus_not_noAdj : ¬ NoAdj corpus := (hasDoublet_iff corpus).mp corpus_has_doublet

/-- No plaintext and no key stream make the strict-rejection keyskip construction print LP2.
    Whatever the alphabet combiner `f`, whatever the plaintext, whatever the key. -/
theorem strict_keyskip_cannot_print_corpus {P K : Type} (f : P → K → Nat) (ps : List P)
    (ks : List K) : go f none ps ks ≠ corpus :=
  not_in_range f corpus corpus_not_noAdj ps ks

end LP2
'''

s = open("chain_lane/corpus_str.txt", encoding="ascii").read()
assert len(s) == 12956, len(s)
out = HEAD + s + TAIL
open("lp2lean/LP2/Corpus.lean", "w", encoding="utf-8", newline="\n").write(out)
print("wrote", len(out), "bytes")

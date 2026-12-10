/-
  LP2 / SampleBound.lean  --  L6: the lag-2 test cannot be run on this book, and that is arithmetic.

  The queue carries "the sample size at which a lag-2 test could tell two constructions apart" as the
  prose figures 464 701 (3 sigma) and 1 290 836 (5 sigma).  `lane_lag2_bound.py` re-derives them from the
  round-18 filter model:

      q      = 1/29                       the uniform coincidence rate
      lambda = 28839/1000000              the coin model's per-lag decay, equal to rho
      e      = (28/29) * lambda^2         the lag-2 excess
      n(k)   = k^2 * q * (1 - q) / e^2    the k-sigma sample size

  and doing it exactly rather than numerically corrects the first figure: with `lambda` exact the excess
  is 0.0008030090272... rather than 0.000803, so n(3) is **464 690**, not 464 701.  The prose figure was
  right to three significant digits and wrong in the fourth.  The theorems below are stated against bounds
  that hold either way.

  This file is Mathlib-free, so everything is an integer inequality after clearing denominators.  Writing
  `A = 28839`, `B = 10^6`, the excess is `e = 28 A^2 / (29 B^2)` and the sample sizes collapse to

      n(k) = k^2 * B^4 / (28 A^4)          (the 1/29 and the 28/29 cancel against e^2)

  so `464600 < n(3)` is `464600 * 28 * A^4 < 9 * B^4`, a comparison of two natural numbers.

  What this buys is narrow and worth stating plainly: the number is no longer inherited, and the
  comparison is a theorem rather than a remark.  It says nothing about whether the constructions are
  distinguishable *in principle* -- the bound is where a rate test would see the difference, and the book
  is thirty-five times below it.  That is why every structural statement in this ledger had to come from
  exact constraints (the filter, the bijection) and not from a rate.
-/

namespace LP2

/-- 28839, the per-lag decay to a million. -/
def decayNum : Nat := 28839

/-- `10^6`, the scale of `decayNum`. -/
def decayDen : Nat := 1000000

/-- The denominator of `n(k)` after clearing: `28 * A^4`. -/
def sampleDen : Nat := 28 * decayNum ^ 4

/-- **L6, first half.**  A 3-sigma rate test for this excess needs more than 464 600 runes
(the exact figure is 464 690). -/
theorem lag2_needs_more_than_the_book : 464600 * sampleDen < 9 * decayDen ^ 4 := by
  decide

/-- The 3-sigma figure is not merely above 464 600: it is below 464 700, which is where the prose number
rounded to.  Stating the pair pins the correction. -/
theorem lag2_between_464600_and_464700 :
    464600 * sampleDen < 9 * decayDen ^ 4 ∧ 9 * decayDen ^ 4 < 464700 * sampleDen := by
  constructor <;> decide

/-- The same at 5 sigma: more than 1 290 000 runes (exactly 1 290 806). -/
theorem lag2_needs_more_for_five_sigma : 1290000 * sampleDen < 25 * decayDen ^ 4 := by
  decide

/-- **L6, second half.**  The book is 12 956 runes, so it is more than thirty-five copies short. -/
theorem corpus_is_thirty_five_times_short : 35 * 12956 < 464600 := by decide

/-- At the book's own length the test is not merely underpowered: the expected excess is below the
3-sigma bar.  With `e N` and `3 sqrt(N q (1-q))` both positive, squaring removes the root and clearing
`29^2 B^4` leaves `(28 A^2 N)^2 < 9 N * 28 * 29 * B^4`. -/
theorem excess_below_three_sigma :
    (28 * decayNum ^ 2 * 12956) ^ 2 < 9 * 12956 * 28 * 29 * decayDen ^ 4 := by
  decide

/-- Strengthened: the expected excess is even below a fifth of the 3-sigma bar. -/
theorem excess_below_a_fifth_of_the_bar :
    (5 * (28 * decayNum ^ 2 * 12956)) ^ 2 < 9 * 12956 * 28 * 29 * decayDen ^ 4 := by
  decide

end LP2

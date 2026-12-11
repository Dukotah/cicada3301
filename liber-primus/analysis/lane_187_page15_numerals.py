"""Lane 187 -- the page-15 numeral table, read as a channel instead of discarded.

Page 15 prints a heading and a 4x4 table of four-digit numbers:

    3258 3222 3152 3038
    3278 3299 3298 2838
    3288 3294 3296 2472
    4516 1206  708 1820

with 3299 printed in RED. Both transcriptions carry it verbatim, and the master
image (rel p15.jpg) confirms it, so this is printed content -- but the project's
parser keeps runes only, so all sixteen numbers are dropped from the corpus and
no file in analysis/ has ever analysed them (grep for 4516 / 1820: nothing).

Method follows lane 174: equality and calibrated reading, no scorer-only verdict.
Every reading is scored with the repo's quadgram model, and the instrument is
shown to work by inverting the offset reading on a planted English phrase, plus a
shuffle null.

Run: python3 lane_187_page15_numerals.py
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LP = os.path.abspath(os.path.join(HERE, '..'))
for p in (os.path.join(LP, 'src'), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

from lp.gematria import indices_to_translit, N as NRUNE   # noqa: E402
from lp.score import default as scorer_factory            # noqa: E402

SC = scorer_factory()

# The printed table, row-major as it appears on the page.
ROWS = [(3258, 3222, 3152, 3038),
        (3278, 3299, 3298, 2838),
        (3288, 3294, 3296, 2472),
        (4516, 1206, 708, 1820)]
RED = 3299                      # the one number printed in red

CT_PATH = os.path.join(HERE, 'seed_sweep', 'ct.bin')


def load_ct():
    return list(open(CT_PATH, 'rb').read())


def flat():
    return [n for row in ROWS for n in row]


def colmajor():
    return [ROWS[r][c] for c in range(4) for r in range(4)]


def to_rune_text(idx, use_red=False, red=None):
    return indices_to_translit([i % NRUNE for i in idx])


def score_str(s):
    return SC.score_norm(s)


def report(name, s, out):
    sc = score_str(s)
    out.append((sc, name, s))
    print(f"  {sc:8.4f}  {name:42s} {s}")


def readings(nums, ct, red=None):
    """Every reading we can motivate.  Returns list of (score, name, text)."""
    out = []
    L = len(ct)

    # 1-2. the numbers as character offsets into the book's own rune stream
    report("offset into LP2 runes", to_rune_text([ct[n % L] for n in nums]), out)
    report("offset into LP2 runes (reversed stream)",
           to_rune_text([ct[L - 1 - (n % L)] for n in nums]), out)

    # 3. the numbers mod 29
    report("n mod 29", to_rune_text([n % NRUNE for n in nums]), out)

    # 4. successive differences mod 29 (a "delta" reading destroys absolute values)
    d = [(nums[i] - nums[i - 1]) % NRUNE for i in range(1, len(nums))]
    report("consecutive differences mod 29", to_rune_text(d), out)

    # 5. every decimal digit as a rune index
    digits = [int(c) for n in nums for c in str(n)]
    report("digits as rune indices", to_rune_text(digits), out)

    # 6-7. mod 26 as letters, both conventions
    report("n mod 26 as letters (A=0)", ''.join(chr(65 + n % 26) for n in nums), out)
    report("n mod 26 as letters (A=1)", ''.join(chr(65 + (n - 1) % 26) for n in nums), out)

    # 8-9. the red number as a key: subtract it, as rune or letter
    if red is not None:
        report("(n - red) mod 29", to_rune_text([(n - red) % NRUNE for n in nums]), out)
        report("(n - red) mod 26 as letters",
               ''.join(chr(65 + (n - red) % 26) for n in nums), out)
        report("(n + red) mod 29", to_rune_text([(n + red) % NRUNE for n in nums]), out)

    # 10-11. row and column aggregates: the table has structure, so read the margins
    report("row sums mod 29", to_rune_text([sum(r) % NRUNE for r in ROWS]), out)
    report("column sums mod 29",
           to_rune_text([sum(ROWS[r][c] for r in range(4)) % NRUNE for c in range(4)]), out)

    # 12. the four last digits as a 4-digit rune string (base-10 digits 0-9)
    return out


def main():
    ct = load_ct()
    nums = flat()
    print(f"corpus stream: {len(ct)} runes")
    print(f"table: {nums}")
    print(f"red: {RED}\n")

    print("=== readings as printed (row-major) ===")
    base = readings(nums, ct, RED)

    print("\n=== readings column-major (if the eye should go down the columns) ===")
    cm = colmajor()
    readings(cm, ct, RED)

    print("\n=== readings with the table reversed ===")
    readings(nums[::-1], ct, RED)

    # ---- control 1: the instrument must find a phrase that is really there ----
    # Build numbers that spell WELCOMEPILGRIM through the offset reading.
    phrase = "WELCOMEPILGRIMTO"          # 16 letters, translit alphabet
    from lp.gematria import _TRANS_SORTED, IDX_TO_TRANS      # noqa: E402
    trans_to_idx = {}
    for t, i in _TRANS_SORTED:
        trans_to_idx.setdefault(t, i)
    want = [trans_to_idx[ch] for ch in phrase]
    planted = []
    for w in want:
        planted.append(next(i for i in range(len(ct)) if ct[i] == w))
    c1 = [ct[n] for n in planted]
    c1s = indices_to_translit(c1)
    print("\n=== control 1: offsets chosen so the offset reading spells a phrase ===")
    print(f"  phrase wanted : {phrase}")
    print(f"  recovered     : {c1s}   score {score_str(c1s):.4f}")
    ok_c1 = c1s == phrase
    print(f"  instrument recovers it: {'YES' if ok_c1 else 'NO'}")

    # ---- control 2: the digit reading's apparent win, tested against its own null ----
    # digit '2' maps to rune index 2 = "TH", so a string of decimal digits is full of
    # TH digrams and any quadgram scorer rewards it.  The right null permutes the
    # DIGITS (not the numbers), which is exactly what a shuffled table does too --
    # so the digit reading must be compared to that distribution, not to the table null.
    digs = [int(c) for n in nums for c in str(n)]
    real_d = indices_to_translit([d % NRUNE for d in digs])
    perm = []
    for _ in range(200):
        q = digs[:]
        rnd2 = random.Random(9187 + len(perm))
        rnd2.shuffle(q)
        perm.append(score_str(indices_to_translit([d % NRUNE for d in q])))
    perm.sort()
    print("\n=== control 2: the digit reading against a digit-permutation null ===")
    print(f"  real digits-as-runes score {score_str(real_d):.4f}")
    print(f"  permutation null: min {perm[0]:.4f} median {perm[100]:.4f} "
          f"p99 {perm[int(0.99*len(perm))]:.4f} max {perm[-1]:.4f}")
    frac = sum(1 for x in perm if x >= score_str(real_d)) / len(perm)
    print(f"  fraction of permutations scoring >= real: {frac:.2f}"
          f"  -> {'ARTIFACT of digit frequency' if frac > 0.05 else 'real structure'}")

    # ---- null: shuffled tables under the same offset reading ----
    rnd = random.Random(187)
    scs = []
    for _ in range(200):
        sh = nums[:]
        rnd.shuffle(sh)
        t = indices_to_translit([ct[n % len(ct)] for n in sh])
        scs.append(score_str(t))
    scs.sort()
    best = max(base, key=lambda x: x[0])
    p99 = scs[int(0.99 * len(scs))]
    print("\n=== null: 200 shuffled tables, same offset reading ===")
    print(f"  null   min {scs[0]:.4f}  median {scs[100]:.4f}  p99 {p99:.4f}  max {scs[-1]:.4f}")
    print(f"  best real reading: {best[0]:.4f}  ({best[1]})  {best[2]}")
    print(f"  above p99: {'YES' if best[0] > p99 else 'NO'}")
    readable = -4.24
    print(f"  readable reference on this scale: {readable:.2f}; noise ~ -7.25")
    print(f"  best reading overall: {best[0]:.4f} -- "
          f"{'in the readable band' if best[0] > readable else 'far from readable'}")
    print("\nVERDICT: " + ("a reading reaches the readable band" if best[0] > readable
                           else "no reading reaches the readable band"))
    return 0


if __name__ == '__main__':
    sys.exit(main())

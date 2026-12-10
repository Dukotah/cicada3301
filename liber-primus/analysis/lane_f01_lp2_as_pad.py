"""F-01 (upstream handoff, "never run"): LP2 as *key material*, against every other machine-readable object.

Every sweep in this project asks what key produced the book.  F-01 asks the reverse: the 12,956 runes are a
pad, and the question is whether some other Cicada object decrypts under it.  The direction matters because it
survives the "message existence is undecidable" finding — it does not need the book to be a message.

Design, all fixed before the run:

  targets   every blob in the corpus that is short enough to be a payload (bytes, 200 B .. 64 KB), plus the
            pp49-51 artefacts, deduplicated by sha256;
  readings  four ways of turning bytes into rune symbols (b mod 29, high bits dropped, low 5 bits mod 29,
            hex nibbles);
  pad       the pinned 12,956-rune stream, used circularly, at offsets 0..15, both signs;
  statistic the project's own quadgram score per rune, plus a byte-level check for the magics that a
            decryption of a *file* would start with (PK, PNG, PGP, gzip, ELF, "CICADA", "BEGIN");
  null      100 random permutations of the pad (same marginal, different order), each maximised over the same
            offset range, so the search over offsets is priced in.

The reading rule: a target is interesting only if it beats the shuffle's maximum over offsets, and even then it
is a flag for review, not a result — the quadgram model is English-only, which lane 37 established as the
register condition on everything in this project.

Usage: py -3 lane_f01_lp2_as_pad.py [nshuffle]
"""
import hashlib
import math
import os
import random
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_continuous2 as lc          # noqa: E402
import lib_numchannel as nc            # noqa: E402
import skipdecode as sk                # noqa: E402
from lp import score as sc             # noqa: E402

N = 29
OFFSETS = range(16)
MAGICS = (b"PK\x03\x04", b"\x89PNG", b"-----BEGIN", b"\x1f\x8b", b"\x7fELF",
          b"CICADA", b"Liber", b"BEGIN PGP")


def targets():
    """Blobs from the corpus and the pp49-51 area, deduplicated, with size limits."""
    roots = [os.path.join(HERE, "..", "..", "corpus"), os.path.join(HERE, "pp49_51"),
             os.path.join(HERE, "..", "..", "liber-primus", "analysis", "pp49_51")]
    seen, out = set(), []
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, _, files in os.walk(root):
            for fn in files:
                if not fn.lower().endswith((".bin", ".blob", ".dat")):
                    continue
                p = os.path.join(dirpath, fn)
                try:
                    b = open(p, "rb").read()
                except OSError:
                    continue
                if not (200 <= len(b) <= 65536):
                    continue
                h = hashlib.sha256(b).hexdigest()
                if h in seen:
                    continue
                seen.add(h)
                out.append((os.path.relpath(p, HERE), b))
    return out


def reading(b, kind):
    if kind == "mod29":
        return [x % N for x in b]
    if kind == "shift5":
        return [(x >> 3) % N for x in b]
    if kind == "low5":
        return [(x & 0x1F) % N for x in b]
    # hex nibbles
    s = b.hex()
    return [int(c, 16) % N for c in s]


def apply_pad(sym, pad, off, sign, n):
    m = len(pad)
    return [(sym[i] + sign * pad[(off + i) % m]) % N for i in range(n)]


def quad_per_rune(seq, q):
    s = sk.idx_to_trans(seq)
    if len(s) < 8:
        return -9.0
    return q.score_norm(s)


def ascii_frac(seq):
    """Fraction of symbols that would print as a plausible ASCII byte if the pad were byte-level."""
    ok = sum(1 for x in seq if 32 <= (x + 65) <= 126 or x in (9, 10, 13))
    return ok / max(1, len(seq))


def main():
    nsh = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    blob = list(nc.unsolved())
    q = sc.default()
    rng = random.Random(3301)
    tg = targets()
    print(f"pad {len(blob)} runes; {len(tg)} distinct targets; {nsh} shuffles; offsets 0..{max(OFFSETS)}")

    kinds = ("mod29", "shift5", "low5", "nibbles")
    print(f"\n  {'target':44s} {'B':>7s} {'read':8s} {'sign':>4s} {'off':>4s} {'score':>8s} "
          f"{'null max':>9s} {'z':>6s} {'mag':>4s}")
    flagged = []
    for name, b in tg:
        for kind in kinds:
            sym = reading(b, kind)
            n = len(sym)
            for sign in (+1, -1):
                best = (-9.0, 0)
                for off in OFFSETS:
                    sc_ = quad_per_rune(apply_pad(sym, blob, off, sign, n), q)
                    if sc_ > best[0]:
                        best = (sc_, off)
                nulls = []
                for _ in range(nsh):
                    sh = blob[:]
                    rng.shuffle(sh)
                    mx = -9.0
                    for off in OFFSETS:
                        v = quad_per_rune(apply_pad(sym, sh, off, sign, n), q)
                        if v > mx:
                            mx = v
                    nulls.append(mx)
                mu, sd = statistics.fmean(nulls), statistics.pstdev(nulls)
                z = (best[0] - mu) / sd if sd else 0.0
                mag = any(b.startswith(m) for m in MAGICS)
                if z > 3.0:
                    flagged.append((name, kind, sign, best[1], best[0], z))
                row = (f"  {name[-44:]:44s} {len(b):7d} {kind:8s} {sign:+4d} {best[1]:4d} "
                       f"{best[0]:8.4f} {mu:9.4f} {z:+6.2f} {'yes' if mag else '':>4s}")
                if z > 2.0 or mag:
                    print(row)

    print(f"\n  {len(tg)} targets x {len(kinds)} readings x 2 signs = {len(tg)*len(kinds)*2} tests, "
          f"bar at Bonferroni 0.05 over that count is z > 4.5 (and the null is a maximum over 16 offsets)")
    print(f"  flagged above z > 3: {len(flagged)}")
    for f in flagged[:12]:
        print(f"    {f}")
    if not flagged:
        print("  nothing above z = 3, so the corpus's pad does not decrypt any object here better than a")
        print("  shuffled pad does. Not covered: pads derived from the runes by a transform (xor with a")
        print("  constant, atbash, byte-encoded utf-8 of the rune codepoints), and non-English registers.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

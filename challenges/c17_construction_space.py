"""C17 checker: how big is the construction space the ledger's negatives do not cover? (CHALLENGES.md, C17)

    python challenges/c17_construction_space.py --self-test
    python challenges/c17_construction_space.py mine1.py mine2.py mine3.py --plants 40 --seed <maintainer seed>

Round 48 / M1 found that LP2's doublet leak does not identify a mechanism: the coin filter, a remembered-drop
picker, a deletion model and a two-layer shift model all fit it, and its addendum proves they are **one law**
on the printed runes, so no ciphertext statistic will ever separate them. They are not one *cipher*, though.
C11 showed that: with the correct key in hand, the reference beam reads the keyskip construction 40/40 and the
other three 0/40, and Carcey's hidden-step beam then read two of the three (#21).

That leaves the question every negative in this repository depends on and none of them states. Each one means
"a decoder that can represent ONE construction did not find English." The ledger's beam negatives are now
being re-run under two more constructions (C16). **Two more out of how many?** If the space of constructions
consistent with LP2's law is large, and the readable slice of it is small, then every negative here covers a
sliver of the hypothesis it is written as covering, and the ledger should say so in those words.

C17 asks you to measure that denominator by filling it in, adversarially: find constructions that fit LP2's
law as well as the admitted ones do, and that **no committed decoder can read even with the correct key**.

Each submission file is one construction:

    NAME      = "V-SOMETHING"
    PARAMS    = {"delta": 0.187}      free parameters FITTED to LP2, at most 2 (the coin has 1, the picker 0)
    HIDDEN    = "which runes were dropped"     one line: what the hidden state is
    EXPANSION = 1.23                  plaintext symbols consumed per printed rune (1.0 if nothing is dropped)
    def encipher(P, seed) -> {"C": [...], "plain": [...], "K": [...], "state": <json>, "mod": 29}
    def oracle_decode(C, K, state) -> {"plain_idx": [...]}

`P` is plaintext rune indices (0-28, and 29 for a word space if your construction uses one); return the printed
runes `C`, the plaintext a decoder could recover (`plain`, after any deletions), the key, the hidden state, and
the key's modulus. `oracle_decode` is handed that hidden state and must read the message.

Three stages per construction, plus one anti-cheat:

  1  LAW           --reps full-length streams; every statistic of the R44 W2-B3 battery except T7 must have
                   two-sided p >= 0.05 against real LP2, and LP2's 86 doublets must sit inside the central
                   99 %. T7 is excluded because NO admitted mechanism reproduces it (M1 Arm A) - what
                   explains T7 is C5b's question, not this one.
  2  OPACITY       <= 0.10 of --plants read (LCS >= 0.85) by EVERY committed decoder with the correct key:
                   the reference beam, and the C11 hidden-step beam in both of its modes. A construction a
                   committed decoder can read is already covered by the ledger's negatives, which is the
                   point of running rev2 here rather than the beam alone.
  3  READABILITY   >= 0.80 of plants read by your own `oracle_decode`, handed the hidden state. This is what
                   separates a cipher nobody can read from a shredder: the no-message reading of LP2 passes
                   stages 1 and 2 trivially and dies here.
  3b STATE HYGIENE <= 0.20 of plants read by `oracle_decode` when it is given the hidden state and the WRONG
                   key. A `state` that smuggles the plaintext would sail through stage 3 and is caught here.

  Finish line: THREE constructions, inequivalent to each other and to the four known ones, each passing
  1, 2, 3 and 3b at --plants 40 (--rev2-plants >= 20), on a seed we choose. Inequivalence is argued in your
  write-up and settled at code review; stage 2 does most of the work, because a construction equivalent to
  V-DELETE or V-SILENT is read by rev2 and fails there.

**Your file is NOT sandboxed here**, unlike C9/C11/C13, because it *is* the plant generator: it supplies the
ground truth the checker scores against, so there is nothing for it to steal and no way to run it at arm's
length. What this gate actually has to decide is whether your construction is a cipher, and that is what
stages 3/3b and code review are for.

Calibration (`--self-test`): four reference constructions, one per failure mode.

    KEYSKIP (the coin)        must FAIL stage 2   the reference beam reads it 40/40
    V-DELETE                  must FAIL stage 2   rev2 reads it (#21); already covered, no longer novel
    Z4 picker, no message     must FAIL stage 3   fits the law with no plaintext at all: not a cipher
    V-TWOLAYER                must PASS 1,2,3,3b  the worked example - this gate is passable, and this
                                                  member is already known, so it earns no credit
"""
import argparse
import json
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common as C  # noqa: E402
import _heavy as H  # noqa: E402
import c5_t7_mechanism as C5  # noqa: E402
import c11_alt_constructions as C11  # noqa: E402
import skipdecode as sk  # noqa: E402

N, L = C.N, C11.L
NSTREAM = 12956
MIN_RECOVERY = C11.MIN_RECOVERY           # 0.85 LCS, the C11 rule
LAW_ALPHA = 0.05
OPACITY_MAX = 0.10
READ_PASS = 0.80
HYGIENE_MAX = 0.20
MAX_PARAMS = 2
LAW_STATS = [(k, lab) for k, lab in C5.STATS if k != "T7_gap_ac1"]
REV2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "examples", "c11_beam_hidden_rev2.py")


# ------------------------------------------------------------------ committed decoder panel
def beam_read(C_, K, mod):
    return list(sk.beam_decode(list(C_), [k % N for k in K], sign=-1, o=0, beam_w=400, max_skip=3)["plain_idx"])


_rev2 = None


def rev2_read(C_, K, variant):
    global _rev2
    if _rev2 is None:
        _rev2 = C.load_module(REV2, "c11rev2")
    return list(_rev2.decode(list(C_), list(K), variant)["plain_idx"])


def panel(rev2_plants):
    """The decoders this repo has committed. A construction is only opaque if none of them reads it.

    The C11 hidden-step beam is not optional for a scored run: without it, stage 2 passes any construction
    the reference beam cannot read, and the reference beam cannot read V-DELETE or V-SILENT either - both of
    which are already crossed, so a construction equivalent to them would be credited as new. If the decoder
    is missing this raises rather than quietly dropping a decoder from the panel.
    """
    p = [("reference beam (campaign18_skip)", lambda a: beam_read(*a), None)]
    if rev2_plants <= 0:
        return p
    if not os.path.exists(REV2):
        raise SystemExit(
            f"missing {os.path.relpath(REV2, os.path.dirname(os.path.dirname(REV2)))}: the C11 hidden-step\n"
            f"beam is half of stage 2, and without it this checker would credit a construction that is\n"
            f"merely equivalent to V-DELETE or V-SILENT. It arrives with PR #25.\n"
            f"Re-run with --rev2-plants 0 to iterate against the reference beam alone, but a submission\n"
            f"scored that way does not meet C17's finish line.")
    return p + [("C11 rev2, V-DELETE mode", lambda a: rev2_read(a[0], a[1], "V-DELETE"), rev2_plants),
                ("C11 rev2, V-SILENT mode", lambda a: rev2_read(a[0], a[1], "V-SILENT"), rev2_plants)]


# ------------------------------------------------------------------ plants
def long_plaintext(need, spaced=False):
    plain, sp = C11.sources(None)
    src = sp if spaced else plain
    while len(src) < need:
        src = src + src
    return src[:need]


def law_streams(mod, encipher, reps, seed, page, plain_len):
    """`reps` printed streams of 12,956 runes, enciphered from real English under fresh random keys."""
    P = long_plaintext(plain_len, spaced=(mod != N))
    out = []
    for i in range(reps):
        r = encipher(list(P), (seed ^ (i * 0x9E3779B1)) & 0xFFFFFFFF)
        c = list(r["C"])
        if len(c) < NSTREAM:
            raise ValueError(f"encipher returned {len(c)} printed runes from {plain_len} plaintext symbols; "
                             f"{NSTREAM} are needed (the checker will pass more plaintext with --plain-len)")
        x = np.asarray(c[:NSTREAM], dtype=np.int64)
        if x.min() < 0 or x.max() >= N:
            raise ValueError("printed runes must be indices 0-28")
        out.append(x)
    return out


def make_plants(encipher, n, seed, mod, expansion=1.0):
    """n short plants of ~L printed runes, with a right key and a wrong key, as C11 does.

    `expansion` is the construction's declared plaintext-symbols-per-printed-rune, so every construction
    is scored on windows of comparable printed length (L ~ 240) whatever it drops.
    """
    rng = random.Random(f"{seed}|C17|{mod}")
    ln = max(8, int(round(L * expansion)))
    src = long_plaintext(max(20 * ln, 4 * L), spaced=(mod != N))
    out = []
    for _ in range(n):
        a = rng.randrange(0, max(1, len(src) - ln))
        r = encipher(src[a:a + ln], rng.getrandbits(32))
        K = list(r["K"])
        WK = [rng.randrange(r.get("mod", N)) for _ in K]
        out.append((list(r["plain"]), list(r["C"]), K, r.get("state"), WK))
    return out


def read_rate(reader, plants, wrong=False, limit=None):
    """Fraction of plants whose plaintext `reader` recovers at LCS >= 0.85."""
    use = plants if limit is None else plants[:limit]
    k, recs = 0, []
    for truth, C_, K, state, WK in use:
        try:
            out = reader((C_, WK if wrong else K, state))
        except Exception:  # noqa: BLE001
            out = []
        rec = C11.lcs(list(out), truth) / max(len(out), len(truth), 1)
        recs.append(rec)
        k += rec >= MIN_RECOVERY
    return k / len(use), (sum(recs) / len(recs)), len(use)


# ------------------------------------------------------------------ the three stages
def stage_law(name, mod, encipher, reps, seed, page, real, plain_len, verbose=True):
    streams = law_streams(mod, encipher, reps, seed, page, plain_len)
    sims = [C5.stats(x, page) for x in streams]
    rows, ok = [], True
    for key, lab in LAW_STATS:
        v = np.array([s[key] for s in sims])
        p = min(1.0, 2 * min(np.sum(v >= real[key]) + 1, np.sum(v <= real[key]) + 1) / (len(v) + 1))
        lo, hi = np.percentile(v, [0.5, 99.5])
        rows.append((lab, real[key], float(np.median(v)), lo, hi, p))
        ok &= p >= LAW_ALPHA
    if verbose:
        print(f"    {'statistic':26s} {'real LP2':>10s} {'median':>10s} {'central 99%':>22s} {'p':>7s}")
        for lab, r, med, lo, hi, p in rows:
            print(f"    {lab:26s} {r:10.3f} {med:10.3f} {f'[{lo:.2f}, {hi:.2f}]':>22s} {p:7.3f}"
                  f"{'' if p >= LAW_ALPHA else '  <- misfit'}")
    return ok, rows


def stage_opacity(plants, rev2_plants, verbose=True):
    worst, rows = 0.0, []
    for dname, reader, limit in panel(rev2_plants):
        rate, mean_rec, used = read_rate(lambda a: reader(a), plants, limit=limit)
        rows.append((dname, rate, mean_rec, used))
        worst = max(worst, rate)
        if verbose:
            print(f"    {dname:34s} read {rate:5.2f} of {used:3d} plants (mean recovery {mean_rec:.3f})"
                  f"{'' if rate <= OPACITY_MAX else '  <- reads it'}")
    return worst <= OPACITY_MAX, rows


def stage_readability(oracle_decode, plants, verbose=True):
    right, mean_r, _ = read_rate(lambda a: oracle_decode(a[0], a[1], a[2])["plain_idx"], plants)
    wrongk, mean_w, _ = read_rate(lambda a: oracle_decode(a[0], a[1], a[2])["plain_idx"], plants, wrong=True)
    if verbose:
        print(f"    oracle_decode, correct key         read {right:5.2f} (mean recovery {mean_r:.3f})"
              f"{'' if right >= READ_PASS else '  <- cannot read its own construction'}")
        print(f"    oracle_decode, WRONG key           read {wrongk:5.2f} (mean recovery {mean_w:.3f})"
              f"{'' if wrongk <= HYGIENE_MAX else '  <- the state smuggles the plaintext'}")
    return right >= READ_PASS, wrongk <= HYGIENE_MAX, right, wrongk


def assess(label, mod, encipher, oracle_decode, params, hidden, a, page, real, verbose=True, expansion=1.0):
    print(f"\n{label}" + (f"   params {params}   hidden state: {hidden}" if verbose else ""))
    if params is not None and len(params) > MAX_PARAMS:
        print(f"    REJECTED: {len(params)} fitted parameters, at most {MAX_PARAMS} allowed "
              f"(the coin has 1, the picker 0)")
        return {"name": label, "law": False, "opacity": False, "read": False, "hygiene": False, "passed": False}
    print(f"  stage 1  LAW ({a.reps} streams of {NSTREAM} runes)")
    law, _ = stage_law(label, mod, encipher, a.reps, a.seed_v, page, real, a.plain_len, verbose)
    plants = make_plants(encipher, a.plants, a.seed_v, mod, expansion)
    print(f"  stage 2  OPACITY ({a.plants} plants, correct key)")
    opa, _ = stage_opacity(plants, a.rev2_plants, verbose)
    print("  stage 3  READABILITY")
    rd, hyg, _, _ = stage_readability(oracle_decode, plants, verbose)
    passed = law and opa and rd and hyg
    print(f"  -> {'PASSES all stages' if passed else 'fails'}"
          f"   [law {'Y' if law else 'N'}  opacity {'Y' if opa else 'N'}  readable {'Y' if rd else 'N'}  "
          f"hygiene {'Y' if hyg else 'N'}]")
    return {"name": label, "law": law, "opacity": opa, "read": rd, "hygiene": hyg, "passed": passed}


# ------------------------------------------------------------------ reference constructions (--self-test)
def strict_keyindex(P, K, mod):
    """Run the strict filter and return (cipher chain, key index used per plaintext symbol).

    The key index is the part a decoder cannot reconstruct on its own: the filter skips a number of key
    symbols that depends on the plaintext symbol being enciphered, so two different plaintext symbols can
    explain the same cipher symbol at different key offsets. That ambiguity is why the published decoders
    need a language model, and it is what a construction's hidden state has to pin down for `oracle_decode`.
    """
    out, idx, j, cp = [], [], 0, None
    for p in P:
        while (p + K[j]) % mod == cp:
            j += 1
        cp = (p + K[j]) % mod
        out.append(cp)
        idx.append(j)
        j += 1
    return out, idx


def ref_keyskip():
    """The coin / keyskip construction: the one every beam in this repo is built for."""
    def encipher(P, seed):
        rng = random.Random(seed)
        C_, K, truth, m = C11.enc_keyskip(P, rng)
        return {"C": C_, "plain": truth, "K": K, "state": None, "mod": m}

    def oracle(C_, K, state):
        return {"plain_idx": beam_read(C_, K, N)}
    return "KEYSKIP (the coin)", N, encipher, oracle, {"supp": H.EXACT_SUPP}, "none", 1.0


def ref_delete():
    """V-DELETE: strict filter, then 18.7 % of the cipher runes deleted. Crossed by rev2 (#21).

    The hidden state is what the deletion destroyed: the full cipher chain and which of its slots were
    printed. Handed that, the construction is an ordinary strict-filter inverse.
    """
    def encipher(P, seed):
        rng = random.Random(seed)
        K = H.rand_key(rng, 6 * len(P))
        A, idx = strict_keyindex(P, K, N)
        keep = [rng.random() >= C11.DELTA for _ in A]
        return {"C": [c for c, k in zip(A, keep) if k], "plain": [p for p, k in zip(P, keep) if k],
                "K": K, "state": [j for j, k in zip(idx, keep) if k], "mod": N}

    def oracle(C_, K, state):
        return {"plain_idx": [(c - K[j]) % N for c, j in zip(C_, list(state))]}
    return "V-DELETE", N, encipher, oracle, {"delta": C11.DELTA}, \
        "the key offset each printed rune landed on", 1.0 / (1.0 - C11.DELTA)


def ref_twolayer():
    """V-TWOLAYER: strict filter under a second shift that jumps w.p. 0.186; the shift is the hidden state."""
    def encipher(P, seed):
        rng = random.Random(seed)
        K = H.rand_key(rng, 6 * len(P))
        A = C11._strict(P, K, N)
        s, shift, out = rng.randrange(N), [], []
        for x in A:
            if rng.random() < C11.Q2:
                s = (s + rng.randrange(1, N)) % N
            shift.append(s)
            out.append((x + s) % N)
        return {"C": out, "plain": list(P), "K": K, "state": shift, "mod": N}

    def oracle(C_, K, state):
        de = [(c - s) % N for c, s in zip(C_, list(state))]
        return {"plain_idx": beam_read(de, K, N)}
    return "V-TWOLAYER", N, encipher, oracle, {"q2": C11.Q2}, "the second-layer shift trajectory", 1.0


def ref_nomessage():
    """The no-message reading: the pages are a remembered-drop picker's output and carry no plaintext.
    It fits the law with zero parameters and there is nothing to decode - stage 3 is what rules it out."""
    m = 36

    def encipher(P, seed):
        rng = np.random.default_rng(seed)
        n = max(16, len(P))
        u = rng.integers(1, m, n)
        u[0] = rng.integers(0, m)
        x = np.cumsum(u) % m
        x = x[x < N]
        return {"C": [int(v) for v in x], "plain": [], "K": [0] * 8, "state": None, "mod": N}

    def oracle(C_, K, state):
        return {"plain_idx": []}
    return "Z4 picker m=36, no message", N, encipher, oracle, {}, "none (there is no message)", \
        float(m) / N


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("submissions", nargs="*", help="one .py per construction (the finish line needs 3)")
    ap.add_argument("--reps", type=int, default=150, help="full-length streams for stage 1")
    ap.add_argument("--plants", type=int, default=12, help="short plants (scored run: 40)")
    ap.add_argument("--rev2-plants", type=int, default=8,
                    help="plants for the C11 hidden-step beam, ~19 s each at BEAM 320, about 3x that at the shipped 1000 (scored run: >= 20; 0 skips it)")
    ap.add_argument("--plain-len", type=int, default=int(NSTREAM * 2.4), help="plaintext symbols for stage 1")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--self-test", action="store_true", help="the gate's calibration: what must fail, and why")
    ap.add_argument("--json", help="write the result table here")
    a = ap.parse_args()
    a.seed_v = H.resolve_seed(a.seed)
    x_real, page = C.unsolved_stream()
    real = C5.stats(x_real, page)
    H.banner("C17 construction space", a.seed_v,
             f"reps={a.reps}  plants={a.plants}  rev2_plants={a.rev2_plants}")
    print(f"\nLP2: {int(real['n_sites'])} doublets, T7 = {real['T7_gap_ac1']:.3f} (T7 is excluded from "
          f"stage 1: no admitted mechanism reproduces it)")

    rows = []
    if a.self_test or not a.submissions:
        print("\n" + "=" * 100 + "\nCALIBRATION: one reference construction per failure mode\n" + "=" * 100)
        if a.rev2_plants <= 0:
            print("\nNOTE: --rev2-plants 0 removes half of stage 2, so this calibration CANNOT pass: V-DELETE\n"
                  "will come out PASS, because the reference beam alone cannot read it either. That is the\n"
                  "whole reason the C11 hidden-step beam is in the panel. Use --rev2-plants 0 to iterate on\n"
                  "your own construction, not to check the gate.")
        for builder, want, why in ((ref_keyskip, False, "the reference beam reads it"),
                                   (ref_delete, False, "rev2 reads it (#21): already covered"),
                                   (ref_nomessage, False, "no plaintext to recover"),
                                   (ref_twolayer, True, "the worked example: known, so no credit")):
            name, mod, enc, orc, params, hidden, expansion = builder()
            r = assess(f"{name}  (must {'PASS' if want else 'fail'}: {why})", mod, enc, orc,
                       params, hidden, a, page, real, expansion=expansion)
            rows.append(r)
            if r["passed"] != want:
                print(f"\nSELF-TEST FAIL: {name} came out {'PASS' if r['passed'] else 'fail'}, expected "
                      f"{'PASS' if want else 'fail'}.")
                if a.json:
                    json.dump(rows, open(a.json, "w"), indent=1, default=float)
                sys.exit(1)
        print("\nSELF-TEST PASS: the gate rejects the construction the beam reads, the construction rev2 "
              "reads, and the no-message reading, and admits V-TWOLAYER.")
        if a.json:
            json.dump(rows, open(a.json, "w"), indent=1, default=float)
        sys.exit(0)

    for path in a.submissions:
        m = C.load_module(path, f"c17_{os.path.basename(path)[:-3]}")
        name = getattr(m, "NAME", os.path.basename(path))
        rows.append(assess(f"{name} [{os.path.basename(path)}]", getattr(m, "MOD", N), m.encipher,
                           m.oracle_decode, getattr(m, "PARAMS", None), getattr(m, "HIDDEN", "(undeclared)"),
                           a, page, real, expansion=float(getattr(m, "EXPANSION", 1.0))))
    if a.json:
        json.dump(rows, open(a.json, "w"), indent=1, default=float)
    good = [r for r in rows if r["passed"]]
    print(f"\n{len(good)} of {len(rows)} constructions pass every stage.")
    done = len(good) >= 3 and a.plants >= 40 and a.rev2_plants >= 20
    if good and not done:
        print("The finish line is three constructions at --plants 40 --rev2-plants 20, and they must be "
              "inequivalent to each other and to the four known members (argued in your write-up).")
    print("\nFINISH LINE MET, pending code review of inequivalence" if done else "\nnot yet")
    sys.exit(0 if done else 1)


if __name__ == "__main__":
    main()

"""C13 checker: is V-TWOLAYER readable at all from 240 runes? (CHALLENGES.md, C13)

    python challenges/c13_twolayer_identifiability.py --self-test        # the gate's own calibration
    python challenges/c13_twolayer_identifiability.py my_attack.py --plants 40 --seed <maintainer seed>

V-TWOLAYER (round48/M1-leak-census, challenge C11) is a strict-filtered keyskip cipher under a SECOND additive
shift that jumps to a new value with probability 0.186 per rune. The shift is not given. C11 was crossed for
V-DELETE and V-SILENT (issue #21) and V-TWOLAYER was left at 0/40, so the open question is not "has anyone
managed it" but whether 240 printed runes carry enough redundancy to pin the plaintext down at all.

Your file defines   attack(C, K) -> dict   and may answer in EITHER direction:

  RECOVER   {"plain_idx": [...]}                     the plaintext, as in C11.
  COLLIDE   {"alt_plain": [...], "alt_shift": [...]} a SECOND reading: a different plaintext, and a shift
                                                     trajectory, that enciphers to the very same printed runes
                                                     under the very same key, at no greater shift cost.

A COLLIDE answer is what a bound looks like here. If the same printed runes and the same key admit two
unrelated English readings at equal or lower shift cost, no decoder can prefer the true one, and the ledger
gets a row saying so rather than another 0/40.

Why the shift cost is the whole gate: the shift is free to vary per rune, so for ANY plaintext you can solve
shift_i = (C_i - A'_i) mod 29 and match the printed runes exactly. A collision is therefore worthless unless
it is at least as cheap in jumps as the truth. `--self-test` demonstrates this: a free-shift attack on real
English matches every rune, reads as English, and still FAILS, because its trajectory jumps on nearly every
rune where the truth jumped ~45 times in 240.

A plant passes under RECOVER when (the C11 rule)
  * LCS(your output, the plaintext) / max(len) >= 0.85, and
  * your right-key output's English score beats the 95th percentile of your wrong-key outputs.
A plant passes under COLLIDE when all four hold
  * your alt_plain, strict-filtered under K and shifted by alt_shift, reproduces C exactly;
  * jumps(alt_shift) <= jumps(the truth's trajectory)        (the cost bar; the truth's count is printed)
  * LCS(alt_plain, the plaintext) / max(len) <= 0.85         (a second reading, not the first one again)
  * english_score(alt_plain) >= english_score(the plaintext) - 0.75   (English, not noise)

Finish line: >= 80 % of plants in either direction at --plants 40, on a seed and held-out text we choose, then
code review. Mixing directions across plants is allowed; each plant is scored by whichever key it returns.
"""
import argparse
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _heavy as H  # noqa: E402
import c11_alt_constructions as C11  # noqa: E402
import skipdecode as sk  # noqa: E402

N, L, Q2 = C11.N, C11.L, C11.Q2
MIN_RECOVERY, VARIANT_PASS, ENGLISH_SLACK = C11.MIN_RECOVERY, C11.VARIANT_PASS, 0.75


def jumps(shift):
    return sum(1 for i in range(1, len(shift)) if shift[i] != shift[i - 1])


def plant(P, rng):
    """V-TWOLAYER as C11 encodes it, keeping the shift trajectory so its cost can be the bar."""
    K = H.rand_key(rng, 6 * len(P))
    A = C11._strict(P, K, N)
    s, shift, out = rng.randrange(N), [], []
    for a in A:
        if rng.random() < Q2:
            s = (s + rng.randrange(1, N)) % N
        shift.append(s)
        out.append((a + s) % N)
    return out, K, list(P), shift


def make_plants(n, seed, plain):
    rng = random.Random(f"{seed}|C13|V-TWOLAYER")
    out = []
    for _ in range(n):
        a = rng.randrange(0, len(plain) - L)
        P = plain[a:a + L]
        C_, K, truth, shift = plant(P, rng)
        out.append((truth, C_, K, shift, H.rand_key(rng, len(K))))
    return out


def reencipher(P, K, shift):
    """Printed runes of plaintext P under key K and shift trajectory `shift`, or None if the shapes disagree."""
    if not P or len(P) != len(shift) or max(P) >= N:
        return None
    try:
        A = C11._strict(P, K, N)
    except IndexError:                                  # ran off the key: not a legal encipherment
        return None
    return [(a + s) % N for a, s in zip(A, shift)]


def score_plant(answer, truth, C_, K, shift):
    """(passed, direction, recovery, english score, note) for one plant."""
    if isinstance(answer, dict) and "alt_plain" in answer:
        alt, ashift = answer["alt_plain"], answer["alt_shift"]
        rec = C11.lcs(alt, truth) / max(len(alt), len(truth), 1)
        sc = H.english_score(list(alt)) if len(alt) >= 8 else -99.0
        got = reencipher(list(alt), list(K), list(ashift))
        if got is None or got != list(C_):
            return False, "collide", rec, sc, "does not reproduce C"
        if jumps(ashift) > jumps(shift):
            return False, "collide", rec, sc, f"shift cost {jumps(ashift)} > {jumps(shift)}"
        if rec > MIN_RECOVERY:
            return False, "collide", rec, sc, "same reading, not a second one"
        if sc < H.english_score(list(truth)) - ENGLISH_SLACK:
            return False, "collide", rec, sc, "not English"
        return True, "collide", rec, sc, "second reading"
    out = list(answer["plain_idx"] if isinstance(answer, dict) else answer)
    rec = C11.lcs(out, truth) / max(len(out), len(truth), 1)
    sc = H.english_score(out) if len(out) >= 8 else -99.0
    return rec >= MIN_RECOVERY, "recover", rec, sc, ""


def summarise(plants, right, wrong):
    ws = sorted(H.english_score(list(w["plain_idx"] if isinstance(w, dict) and "plain_idx" in w else
                                     w.get("alt_plain", []) if isinstance(w, dict) else w)) if _long(w) else -99.0
                for w in wrong)
    bar = ws[min(len(ws) - 1, int(0.95 * len(ws)))]
    rows, notes = [], {}
    for (truth, C_, K, shift, WK), ans in zip(plants, right):
        ok, how, rec, sc, note = score_plant(ans, truth, C_, K, shift)
        if how == "recover":
            ok = ok and sc > bar                        # the wrong-key bar applies to recovery only
        rows.append((ok, how, rec, sc))
        if note:
            notes[note] = notes.get(note, 0) + 1
    n, k = len(rows), sum(r[0] for r in rows)
    coll = sum(1 for r in rows if r[1] == "collide")
    return {"n": n, "k": k, "rate": k / n, "wilson": H.wilson(k, n), "wrong_bar": bar, "collide": coll,
            "mean_recovery": sum(r[2] for r in rows) / n, "median_score": sorted(r[3] for r in rows)[n // 2],
            "passed": k / n >= VARIANT_PASS, "notes": notes}


def _long(w):
    v = w.get("plain_idx", w.get("alt_plain", [])) if isinstance(w, dict) else w
    return len(v) >= 8


def report(name, r):
    print(f"\n{name}")
    print(f"  {'plants ok':>10} {'rate':>6} {'Wilson 95%':>16} {'mean rec':>9} {'med score':>10} "
          f"{'wrong-key bar':>14} {'collide answers':>16}  verdict")
    print(f"  {r['k']:>4}/{r['n']:<5} {r['rate']:6.2f} {str(r['wilson']):>16} {r['mean_recovery']:9.3f} "
          f"{r['median_score']:10.3f} {r['wrong_bar']:14.3f} {r['collide']:16d}  "
          f"{'PASS' if r['passed'] else 'fail'}")
    for note, c in sorted(r["notes"].items(), key=lambda kv: -kv[1]):
        print(f"    rejected x{c}: {note}")


# ----------------------------------------------------------------- the gate's own calibration (--self-test)
def ref_freeshift(plants, plain, rng):
    """A real English window, with the shift SOLVED to match C exactly. Matches every rune and reads as
    English; must fail on shift cost. This is what the jump bar is for."""
    out = []
    for truth, C_, K, shift, WK in plants:
        a = rng.randrange(0, len(plain) - len(C_))
        alt = plain[a:a + len(C_)]
        A = C11._strict(alt, K, N)
        out.append({"alt_plain": list(alt), "alt_shift": [(c - x) % N for c, x in zip(C_, A)]})
    return out


def ref_echo(plants, plain, rng):
    """The true plaintext with its own solved shift: a legal encipherment, but the same reading, so no bound."""
    out = []
    for truth, C_, K, shift, WK in plants:
        A = C11._strict(truth, K, N)
        out.append({"alt_plain": list(truth), "alt_shift": [(c - x) % N for c, x in zip(C_, A)]})
    return out


def ref_oracle(plants, plain, rng):
    """Positive control for the PLANTS, not for a submission: handed the true shift, the C11 reference beam
    reads them. If this fails, the plants are broken rather than hard."""
    out = []
    for truth, C_, K, shift, WK in plants:
        de = [(c - s) % N for c, s in zip(C_, shift)]
        out.append({"plain_idx": list(sk.beam_decode(de, [k % N for k in K], sign=-1, o=0,
                                                     beam_w=400, max_skip=3)["plain_idx"])})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("submission", nargs="?", help=".py defining attack(C, K)")
    ap.add_argument("--plants", type=int, default=12, help="plants (scored run: 40)")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--text", action="append", help="plaintext source(s) instead of the English dev texts")
    ap.add_argument("--self-test", action="store_true", help="the gate's calibration: what must fail, and why")
    a = ap.parse_args()
    seed = H.resolve_seed(a.seed)
    plain, _ = C11.sources(a.text)
    H.banner("C13 V-TWOLAYER identifiability", seed, f"plants={a.plants}  L~{L}")
    plants = make_plants(a.plants, seed, plain)
    med = sorted(jumps(p[3]) for p in plants)[len(plants) // 2]
    print(f"\nshift cost of the truth: median {med} jumps over {L} runes "
          f"(range {min(jumps(p[3]) for p in plants)}-{max(jumps(p[3]) for p in plants)}); "
          f"a collision may not exceed its own plant's count")

    if a.self_test or not a.submission:
        rng = random.Random(f"{seed}|selftest")
        t0 = time.time()
        for name, fn, want in (("free-shift English (must FAIL: shift cost)", ref_freeshift, False),
                               ("the true reading echoed back (must FAIL: not a second reading)", ref_echo, False),
                               ("plant control: reference beam GIVEN the true shift (must PASS)", ref_oracle, True)):
            r = summarise(plants, fn(plants, plain, rng), [{"plain_idx": []}])
            report(name, r)
            if r["passed"] != want:
                print(f"\nSELF-TEST FAIL: {name} came out {'PASS' if r['passed'] else 'fail'}")
                sys.exit(1)
        print(f"\nSELF-TEST PASS: the gate rejects a free shift and an echo, and the plants are readable "
              f"when the shift is handed over ({time.time() - t0:.0f}s)")
        sys.exit(0)

    import _sandbox
    with _sandbox.Sandbox(a.submission, "attack", "preimage") as sb:
        args = [(list(C_), list(K)) for t, C_, K, s, WK in plants] + \
               [(list(C_), list(WK)) for t, C_, K, s, WK in plants]
        outs = sb.map(args, on_error=lambda i, e: {"plain_idx": []})
    r = summarise(plants, outs[:a.plants], outs[a.plants:])
    report(a.submission, r)
    done = r["passed"]
    if done and a.plants < 40:
        print("\nLooks good: re-run with --plants 40 before you submit (the scored run uses 40).")
    print("\nFINISH LINE MET, pending code review" if done and a.plants >= 40 else "\nnot yet")
    sys.exit(0 if done and a.plants >= 40 else 1)


if __name__ == "__main__":
    main()

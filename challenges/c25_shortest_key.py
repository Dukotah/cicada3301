"""C25 checker: the shortest key (CHALLENGES.md, C25; language in challenges/c25/KEYLANG.md).

    python challenges/c25_shortest_key.py --cost "keyskip - 1234 : phi(prime(n))"     # price a program, bits
    python challenges/c25_shortest_key.py --mock 3 --program my.key                     # excess on sealed mock 3
    python challenges/c25_shortest_key.py --lp2 --program my.key                        # excess on LP2 (12,956 runes)
    python challenges/c25_shortest_key.py --dev-mock --seed 7                           # unsealed practice mock + answer
    python challenges/c25_shortest_key.py --self-test                                   # calibration, measured
    add --json to any of them for machine-readable output

    excess = L_null(C) - L(C | f) - L(f)       (bits)

L(f) is the program's prefix-free codelength (keylang.py), L_null(C) the cipher's codelength under the admitted
filtered-uniform law with the most favourable repeat rate (codelength.null_bits), and L(C | f) the codelength of the
cipher given the program's keystream: a beam-restricted forward sum over hidden skips / deletions / silent symbols
and the plaintext under the pinned panel-R36 trigram LM (12 registers, log2 12 bits for the choice). For every
program, 2^-L(C|f) is a sub-probability over ciphertexts, so by Kraft + Markov

    P_null( the best excess over ALL KEYLANG programs >= s ) <= 2^-s        (codelength.py docstring: the proof)

Finish lines: a sealed mock is CROSSED by any program with excess >= 20 bits on it (false-win <= 2^-20 ~ 1e-6,
whatever was searched). On LP2, excess >= 30 bits (<= 2^-30 ~ 1e-9) is flagged-for-oracle (HUMAN-ORACLE.md).

Exit codes: --mock 0 = crossed, 1 = not; --lp2 0 = flagged (>= 30), 1 = not; --self-test 0 = pass, 1 = fail.
"""
import argparse
import hashlib
import json
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "c25"))
import _common  # noqa: E402,F401  (sys.path for lp / skipdecode)
import keylang as KL  # noqa: E402
import codelength as CL  # noqa: E402
import encipher as EN  # noqa: E402
from lp import gematria as gp  # noqa: E402

C25 = os.path.join(HERE, "c25")
MOCK_BAR, LP2_BAR = 20.0, 30.0


# ------------------------------------------------------------------------------------------------- inputs
def read_program(path_or_text):
    text = open(path_or_text, encoding="utf-8").read() if os.path.exists(path_or_text) else path_or_text
    return KL.parse_program(text)


def mock_cipher(k):
    path = os.path.join(C25, f"mock{k}.txt")
    return gp.runes_to_indices(open(path, encoding="utf-8").read())


def lp2_cipher():
    x, _ = _common.unsolved_stream()
    return [int(v) for v in x]


def fmt(x):
    return "-inf" if x == -math.inf else ("inf" if x == math.inf else f"{x:,.1f}")


# ------------------------------------------------------------------------------------------------- --cost
def cost_report(text):
    p = KL.parse_program(text, default_header=("keyskip", -1, 0))
    implied = ":" not in text
    return {"program": str(p), "header_assumed": implied, "L_f_bits": p.bits(), "header_bits": p.header_bits(),
            "expression_bits": p.expr.bits(), "nodes": p.expr.nodes(), "codeword": p.code(),
            "Kraft_weight": 2.0 ** -p.bits()}


# ------------------------------------------------------------------------------------------------- evaluate
def evaluate(C, prog, want_plain=True):
    t = time.time()
    r = CL.excess(C, prog, want_plain=want_plain)
    out = {"program": str(prog), "n": len(C), "L_null": r["L_null"], "L_C_given_f": r["L_C_given_f"],
           "L_f": r["L_f"], "excess": r["excess"], "invalid": r.get("invalid"), "register": r.get("register"),
           "seconds": round(time.time() - t, 1)}
    if want_plain and r.get("plain"):
        sym = [gp.IDX_TO_TRANS[p] if p < 29 else "_" for p in r["plain"][:240]]
        out["plaintext_head"] = "".join(sym)
    return out


def print_eval(res, bar, what):
    print(f"{what}: {res['program']}")
    if res.get("invalid"):
        print(f"  INVALID program: {res['invalid']}  (excess -inf)")
        return
    print(f"  n = {res['n']} runes   L_null = {fmt(res['L_null'])}   L(C|f) = {fmt(res['L_C_given_f'])}   "
          f"L(f) = {res['L_f']}   best register {res['register']}   ({res['seconds']} s)")
    print(f"  EXCESS = {fmt(res['excess'])} bits   (bar {bar:.0f}; chance of any program reaching it "
          f"<= 2^-{bar:.0f})")
    if res.get("plaintext_head"):
        print(f"  best-path plaintext (first 240 printed runes): {res['plaintext_head'][:240]}")


# ------------------------------------------------------------------------------------------------- dev mock
DEV_FAMILIES = [
    "phi(prime(n))", "prime(n) xor (n * {a})", "S(gem(n)) + {a}", "S(fib(n)) xor {a}",
    "interleave(phi(n + {a}), sigma(n))", "sigma(n) + (n * {a})", "pi(n * {a}) + n",
]


def dev_mock(seed, n=2000):
    """An unsealed practice mock from the committed English dev texts (NOT the sealed mocks' texts)."""
    import _heavy as H
    rng = random.Random(f"c25-dev|{seed}")
    fam = rng.choice(DEV_FAMILIES).format(a=rng.randrange(2, 60))
    cons = rng.choice(KL.CONSTRUCTIONS)
    prog = KL.Program(cons, rng.choice((-1, 1)), rng.randrange(0, 5000), KL.parse_expr(fam))
    sents = H.english_sentences()
    words = [w for s in sents for w in s]
    a = rng.randrange(0, len(words) - 4 * n)
    P = []
    for w in words[a:a + 3 * n]:
        P.extend(w)
        if cons == "V-SILENT":
            P.append(29)
    K = prog.keystream(CL.key_length(n) + 400).tolist()
    C, plain, _ = EN.encipher(P, K, cons, prog.sign, random.Random(rng.getrandbits(64)), n)
    return prog, C, plain


# ------------------------------------------------------------------------------------------------- self-test
C21_FAMILY = {   # challenges/examples/c21_baseline/solve.py families() as KEYLANG ("2^n" is not expressible)
    "prime": "prime(n)", "prime-1": "prime(n) - 1", "prime+1": "prime(n) + 1", "totient(n)": "phi(n + 1)",
    "totient(n+1)": "phi(n + 2)", "n": "n", "n+1": "n + 1", "n^2": "n * n", "(n+1)^2": "(n + 1) * (n + 1)",
    "triangular": "n * (n + 1) // 2", "fib": "fib(n + 1)",
}
R22_X4 = {"prime value": "prime(n)", "prime index": "pi(n)", "totient": "phi(n)", "LP1 phi(prime)": "phi(prime(n))"}


def baseline_programs():
    out = []
    exprs = dict(C21_FAMILY)
    exprs.update({k: v for k, v in R22_X4.items() if v not in C21_FAMILY.values()})
    for name, e in exprs.items():
        for cons in KL.CONSTRUCTIONS:
            for sign in (-1, 1):
                out.append((name, KL.Program(cons, sign, 0, KL.parse_expr(e))))
    return out


def _calib_job(args):
    """One random-key ciphertext x a list of programs -> list of (excess, program str, L_f)."""
    seed, n, n_random = args
    import _heavy as H
    rng = random.Random(f"c25-calib|{seed}")
    cons = KL.CONSTRUCTIONS[seed % 3]
    M = EN.MOD[cons]
    P = _calib_job.plain_spaced if cons == "V-SILENT" else _calib_job.plain
    a = rng.randrange(0, len(P) - 3 * n)
    K = [rng.randrange(M) for _ in range(4 * n + 64)]                       # truly random key: the null
    C, _, _ = EN.encipher(P[a:a + 3 * n], K, cons, rng.choice((-1, 1)), rng, n)
    progs = [KL.random_program(rng) for _ in range(n_random)]
    bl = baseline_programs()
    progs += [p for _, p in rng.sample(bl, min(6, len(bl)))]
    res = []
    for p in progs:
        r = CL.excess(C, p, want_plain=False)
        res.append((r["excess"], str(p), r["L_f"]))
    return {"seed": seed, "construction": cons, "n": n, "results": res}


def _init_worker():
    import _heavy as H
    sents = H.english_sentences()
    _calib_job.plain = [x for s in sents for w in s for x in w]
    sp = []
    for s in sents:
        for w in s:
            sp.extend(w)
            sp.append(29)
    _calib_job.plain_spaced = sp
    CL.lm()


def kraft_checks():
    """(1) program code: explicit codewords prefix-free and Kraft sum <= 1 on an enumerated slice."""
    exprs = KL.enumerate_exprs(3)
    progs = [KL.Program(c, s, o, e) for e in exprs for c in KL.CONSTRUCTIONS for s in (-1, 1) for o in range(4)]
    codes = sorted(p.code() for p in progs)
    prefix_free = all(not codes[i + 1].startswith(codes[i]) for i in range(len(codes) - 1))
    lens_ok = all(len(p.code()) == p.bits() for p in progs)
    ksum = sum(2.0 ** -p.bits() for p in progs)
    return {"programs_enumerated": len(progs), "prefix_free": prefix_free, "codeword_length_equals_L_f": lens_ok,
            "kraft_sum_slice": ksum, "pass": prefix_free and lens_ok and ksum <= 1.0}


def subprob_checks(seed=11):
    """(2) for each construction, the forward code over ALL 841 ciphertexts of length 2 sums to <= 1 (pinned beam)."""
    import itertools
    rng = random.Random(seed)
    out = {}
    for cons in KL.CONSTRUCTIONS:
        M = EN.MOD[cons]
        K = [rng.randrange(M) for _ in range(CL.key_length(2))]
        sign = rng.choice((-1, 1))
        tot = 0.0
        for C in itertools.product(range(29), repeat=2):
            tot += 2.0 ** -CL.code_given_key(list(C), K, cons, sign)["bits"]
        out[cons] = tot
    return {"sums": out, "pass": all(v <= 1.0 + 1e-9 for v in out.values())}


def null_law_check(seed=12, n=20000):
    """(3) the printed chain's repeat rate under a random key matches codelength.p0_of for each construction."""
    import _heavy as H
    rng = random.Random(seed)
    plain = H.english_stream()[:3 * n]
    out = {}
    for cons in KL.CONSTRUCTIONS:
        M = EN.MOD[cons]
        P = plain
        if cons == "V-SILENT":
            P = []
            for i, x in enumerate(plain):
                P.append(x)
                if rng.random() < 0.2:
                    P.append(29)
        K = [rng.randrange(M) for _ in range(5 * n)]
        C, _, _ = EN.encipher(P, K, cons, -1, rng, n)
        D = sum(C[i] == C[i - 1] for i in range(1, len(C)))
        p0 = CL.p0_of(cons)
        exp = p0 * (len(C) - 1)
        out[cons] = {"n": len(C), "doublets": D, "expected": round(exp, 1), "z": round((D - exp) / math.sqrt(exp), 2)}
    return {"by_construction": out, "pass": all(abs(v["z"]) < 4 for v in out.values())}


def plant_checks(seed=3301, n=2000):
    """(b) phi(prime(n)) planted at an unknown offset must clear 20 bits; (c) wrong-but-similar programs must not."""
    import _heavy as H
    rng = random.Random(f"c25-plant|{seed}")
    plain = H.english_stream()
    off = rng.randrange(100, 1 << 14)
    rows = []
    for cons in KL.CONSTRUCTIONS:
        truth = KL.Program(cons, -1, off, KL.parse_expr("phi(prime(n))"))
        a = rng.randrange(0, len(plain) - 4 * n)
        P = plain[a:a + 3 * n]
        if cons == "V-SILENT":
            P2 = []
            for x in P:
                P2.append(x)
                if rng.random() < 0.2:
                    P2.append(29)
            P = P2
        K = truth.keystream(CL.key_length(n) + 400).tolist()
        C, _, _ = EN.encipher(P, K, cons, -1, random.Random(rng.getrandbits(64)), n)
        cand = [("TRUE phi(prime(n))", truth, True)]
        if cons == "keyskip":
            for lab, e, o, s, c2 in [
                ("offset + 97", "phi(prime(n))", off + 97, -1, cons), ("sign flipped", "phi(prime(n))", off, 1, cons),
                ("sigma(prime(n)) (= key + 2)", "sigma(prime(n))", off, -1, cons),
                ("prime(n) (= key + 1)", "prime(n)", off, -1, cons),
                ("phi(prime(n)) xor 1", "phi(prime(n)) xor 1", off, -1, cons),
                ("phi(prime(2n))", "phi(prime(at(n, 2*n)))", off, -1, cons),
                ("prime(phi(n))", "prime(phi(n))", off, -1, cons),
                ("phi(prime(n)) offset 0 (C21's blind spot)", "phi(prime(n))", 0, -1, cons),
                ("[read] offset + 1 (same keystream, shifted)", "phi(prime(n))", off + 1, -1, cons),
                ("[read] right key, V-DELETE model", "phi(prime(n))", off, -1, "V-DELETE"),
            ]:
                cand.append((lab, KL.Program(c2, s, o, KL.parse_expr(e)), lab.startswith("[read]")))
        for lab, p, is_true in cand:
            r = CL.excess(C, p, want_plain=False)
            rows.append({"construction": cons, "program": lab, "L_f": p.bits(), "excess": r["excess"],
                         "should_clear": is_true if not lab.startswith("[read]") else None})
    ok = all((r["excess"] >= MOCK_BAR) == r["should_clear"] for r in rows if r["should_clear"] is not None)
    return {"offset": off, "n": n, "rows": rows, "pass": ok}


def commitments_check():
    path = os.path.join(C25, "COMMITMENTS.json")
    if not os.path.exists(path):
        return {"pass": True, "note": "no COMMITMENTS.json (pre-publication)"}
    c = json.load(open(path))
    bad = []
    for k, m in c["mocks"].items():
        b = open(os.path.join(C25, m["cipher_file"]), "rb").read()
        if hashlib.sha256(b).hexdigest() != m["cipher_file_sha256"]:
            bad.append(f"mock{k} file hash")
        if len(gp.runes_to_indices(b.decode("utf-8"))) != m["printed_runes"]:
            bad.append(f"mock{k} rune count")
    for name in ("keylang", "codelength", "encipher"):
        h = hashlib.sha256(open(os.path.join(C25, f"{name}.py"), "rb").read()).hexdigest()
        if h != c.get(f"{name}_sha256"):
            bad.append(f"{name}.py differs from the version the mocks were sealed with")
    return {"pass": not bad, "problems": bad}


def tail_table(maxes, svals=(-50, -20, -10, -5, 0, 5, 10, 15, 20)):
    n = len(maxes)
    return [{"s": s, "P_emp(max excess >= s)": sum(m >= s for m in maxes) / n if n else 0.0,
             "bound 2^-s": min(1.0, 2.0 ** -s)} for s in svals]


def self_test(n_ciphers, n_random, n_len, workers, quick, as_json):
    t0 = time.time()
    rep = {}
    say = (lambda *a, **k: None) if as_json else print
    say("C25 self-test (calibration, measured)\n")
    rep["kraft"] = kraft_checks()
    say(f"[1] program code: {rep['kraft']['programs_enumerated']:,} enumerated programs, prefix-free "
        f"{rep['kraft']['prefix_free']}, |codeword| = L(f) {rep['kraft']['codeword_length_equals_L_f']}, "
        f"Kraft sum on the slice {rep['kraft']['kraft_sum_slice']:.4f} <= 1")
    if not quick:
        rep["subprob"] = subprob_checks()
        say("[2] L(C|f) is a sub-probability: sum over all 841 length-2 ciphertexts of 2^-L(C|f) = "
            + ", ".join(f"{k} {v:.6f}" for k, v in rep["subprob"]["sums"].items()) + "  (must be <= 1)")
    rep["null_law"] = null_law_check()
    say("[3] null law (repeat rate of the printed chain under a random key vs the exact p0):")
    for k, v in rep["null_law"]["by_construction"].items():
        say(f"      {k:9s} n={v['n']:,} doublets {v['doublets']} expected {v['expected']} z={v['z']}")
    rep["plants"] = plant_checks()
    say(f"[4] plant phi(prime(n)) at hidden offset {rep['plants']['offset']} (n = {rep['plants']['n']}):")
    say(f"      {'construction':10s} {'program':46s} {'L(f)':>5} {'excess':>10}  verdict")
    for r in rep["plants"]["rows"]:
        v = "clears" if r["excess"] >= MOCK_BAR else "does not clear"
        tag = "" if r["should_clear"] is None else ("  ok" if (r["excess"] >= MOCK_BAR) == r["should_clear"] else "  WRONG")
        say(f"      {r['construction']:10s} {r['program'][:46]:46s} {r['L_f']:>5} {fmt(r['excess']):>10}  {v}{tag}")
    # (a) Occam calibration
    jobs = [(s, n_len, n_random) for s in range(n_ciphers)]
    say(f"[5] Occam calibration: {n_ciphers} random-key ciphertexts (n = {n_len}, constructions cycled) x "
        f"({n_random} random KEYLANG programs + 6 baseline-family programs) ...", flush=True)
    if workers > 1:
        import multiprocessing as mp
        with mp.get_context("fork").Pool(workers, initializer=_init_worker) as pool:
            out = pool.map(_calib_job, jobs, chunksize=1)
    else:
        _init_worker()
        out = [_calib_job(j) for j in jobs]
    allx = [x for o in out for x, _, _ in o["results"]]
    valid = [x for x in allx if x > -math.inf]
    maxes = [max(x for x, _, _ in o["results"]) for o in out]
    best = max(((x, p, o["seed"]) for o in out for x, p, _ in o["results"]), key=lambda t: t[0])
    qs = sorted(valid)
    rep["occam"] = {"ciphertexts": n_ciphers, "n": n_len, "programs_per_cipher": n_random + 6,
                    "decodes": len(allx), "valid_programs": len(valid), "max_excess": best[0],
                    "max_excess_program": best[1], "median_excess": qs[len(qs) // 2] if qs else None,
                    "p99_excess": qs[int(0.99 * (len(qs) - 1))] if qs else None,
                    "by_construction_max": {c: max((max(x for x, _, _ in o["results"]) for o in out
                                                    if o["construction"] == c), default=None)
                                            for c in KL.CONSTRUCTIONS},
                    "tail_of_per_cipher_max": tail_table(maxes),
                    "count_ge_20": sum(x >= 20 for x in allx), "count_ge_10": sum(x >= 10 for x in allx)}
    oc = rep["occam"]
    say(f"      decodes {oc['decodes']:,} ({oc['valid_programs']:,} valid programs); excess median {fmt(oc['median_excess'])}, "
        f"99th pct {fmt(oc['p99_excess'])}, MAX {fmt(oc['max_excess'])} ({oc['max_excess_program']})")
    say("      max by construction: " + ", ".join(f"{k} {fmt(v)}" for k, v in oc["by_construction_max"].items()))
    say(f"      {'s':>5} {'P_emp(max over programs >= s)':>30} {'Kraft bound 2^-s':>18}")
    for row in oc["tail_of_per_cipher_max"]:
        say(f"      {row['s']:>5} {row['P_emp(max excess >= s)']:>30.4f} {row['bound 2^-s']:>18.3g}")
    say(f"      excess >= 10: {oc['count_ge_10']}   excess >= 20: {oc['count_ge_20']}  (must be 0)")
    rep["commitments"] = commitments_check()
    say(f"[6] published mocks vs COMMITMENTS.json: {'ok' if rep['commitments']['pass'] else rep['commitments']}")
    tail_ok = all(r["P_emp(max excess >= s)"] <= max(r["bound 2^-s"], 3.0 / max(1, n_ciphers))
                  for r in oc["tail_of_per_cipher_max"] if r["s"] >= 0)
    ok = (rep["kraft"]["pass"] and rep.get("subprob", {"pass": True})["pass"] and rep["null_law"]["pass"]
          and rep["plants"]["pass"] and oc["count_ge_20"] == 0 and tail_ok and rep["commitments"]["pass"])
    rep["pass"] = ok
    rep["seconds"] = round(time.time() - t0)
    say(f"\nSELF-TEST {'PASS' if ok else 'FAIL'}  ({rep['seconds']} s)")
    return rep


# ------------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cost", metavar="PROGRAM", help="price a program (bare expression: 'keyskip - 0' header)")
    ap.add_argument("--mock", type=int, choices=range(1, 6), metavar="K", help="sealed mock 1-5")
    ap.add_argument("--lp2", action="store_true", help="the 12,956-rune unsolved stream")
    ap.add_argument("--program", help="program file (or the program text itself)")
    ap.add_argument("--dev-mock", action="store_true", help="unsealed practice mock with its answer")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--out", help="--dev-mock: write the ciphertext here (default: c25_devmock_<seed>.txt)")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--quick", action="store_true", help="--self-test: small calibration (a few minutes)")
    ap.add_argument("--calib-ciphers", type=int, default=None)
    ap.add_argument("--calib-programs", type=int, default=None)
    ap.add_argument("--calib-n", type=int, default=300)
    ap.add_argument("--save", help="--self-test: also write the JSON report here")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if a.cost:
        r = cost_report(a.cost)
        if a.json:
            print(json.dumps(r, indent=1))
        else:
            print(f"{r['program']}{'   (header keyskip - 0 assumed)' if r['header_assumed'] else ''}")
            print(f"  L(f) = {r['L_f_bits']} bits = header {r['header_bits']} + expression {r['expression_bits']}"
                  f"   ({r['nodes']} nodes of {KL.MAX_NODES})")
            print(f"  codeword {r['codeword']}")
        return 0

    if a.mock or a.lp2:
        if not a.program:
            ap.error("--program is required")
        prog = read_program(a.program)
        C = mock_cipher(a.mock) if a.mock else lp2_cipher()
        res = evaluate(C, prog)
        bar = MOCK_BAR if a.mock else LP2_BAR
        res["bar"] = bar
        res["crossed" if a.mock else "flagged_for_oracle"] = res["excess"] >= bar
        if a.json:
            print(json.dumps(res, indent=1))
        else:
            print_eval(res, bar, f"mock {a.mock}" if a.mock else "LP2")
            if a.mock:
                print(f"  {'CROSSED (any program with excess >= 20 crosses a mock)' if res['crossed'] else 'not crossed'}")
            else:
                print(f"  {'FLAGGED FOR ORACLE: post it on the LP2 board and in HUMAN-ORACLE.md' if res['flagged_for_oracle'] else 'below the 30-bit oracle bar; post it on the LP2 board anyway'}")
        return 0 if res["excess"] >= bar else 1

    if a.dev_mock:
        import _heavy as H
        seed = H.resolve_seed(a.seed)
        prog, C, plain = dev_mock(seed)
        path = a.out or f"c25_devmock_{seed}.txt"
        with open(path, "w", encoding="utf-8") as f:
            for i in range(0, len(C), 60):
                f.write(H.to_runes(C[i:i + 60]) + "/\n")
        res = evaluate(C, prog)
        if a.json:
            print(json.dumps({"seed": seed, "file": path, "answer": str(prog), **res}, indent=1))
        else:
            print(f"dev mock, seed {seed}: {len(C)} runes written to {path}")
            print(f"ANSWER (unsealed, practice only): {prog}")
            print_eval(res, MOCK_BAR, "answer")
        return 0

    if a.self_test:
        if a.quick:
            nc, npg = a.calib_ciphers or 12, a.calib_programs or 6
        else:
            nc, npg = a.calib_ciphers or 200, a.calib_programs or 24
        rep = self_test(nc, npg, a.calib_n, a.workers, a.quick, a.json)
        if a.save:
            json.dump(rep, open(a.save, "w"), indent=1)
        if a.json:
            print(json.dumps(rep, indent=1))
        return 0 if rep["pass"] else 1

    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())

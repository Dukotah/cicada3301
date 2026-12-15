"""C25 in-house baseline: the repo's existing hand-picked arithmetic key families, priced as KEYLANG programs.

    python challenges/examples/c25_baseline.py [--workers 2] [--out challenges/examples/c25_baseline.json]

Programs (c25_shortest_key.baseline_programs):
  * C21's stream stage (challenges/examples/c21_baseline/solve.py families()): prime, prime-1, prime+1, totient(n),
    totient(n+1), n, n+1, n^2, (n+1)^2, triangular, fib. ("2^n" is not expressible in KEYLANG v1: no exponent.)
  * Round 22 X4 (analysis/round22/C-literal-imperatives): prime value, prime index (pi), totient, plus LP1's
    phi(prime(n)). (X4's atbash variants re-label the CIPHER, which is not a key, so they are not priced.)
  each x 3 constructions x 2 signs at offset 0, on the five sealed mocks and on LP2;
  * and on LP2 only: phi(prime(n)) under keyskip at every offset 0..127, both signs (C21 misses an unknown offset).
"""
import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import c25_shortest_key as S  # noqa: E402
import keylang as KL  # noqa: E402
import codelength as CL  # noqa: E402

_T = {}


def _init():
    CL.lm()
    _T["lp2"] = S.lp2_cipher()
    for k in range(1, 6):
        _T[f"mock{k}"] = S.mock_cipher(k)


def _job(args):
    target, name, src = args
    p = KL.parse_program(src)
    t = time.time()
    r = CL.excess(_T[target], p, want_plain=False)
    return {"target": target, "family": name, "program": src, "L_f": p.bits(), "excess": r["excess"],
            "L_null": r["L_null"], "L_C_given_f": r["L_C_given_f"], "invalid": r.get("invalid"),
            "seconds": round(time.time() - t, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default=os.path.join(HERE, "c25_baseline.json"))
    ap.add_argument("--targets", default="mock1,mock2,mock3,mock4,mock5,lp2")
    ap.add_argument("--constructions", default="keyskip,V-DELETE,V-SILENT")
    ap.add_argument("--no-sweep", action="store_true", help="skip the LP2 phi(prime) offset sweep")
    a = ap.parse_args()
    targets = a.targets.split(",")
    jobs = []
    for t in targets:
        for name, p in S.baseline_programs():
            if p.construction in a.constructions.split(","):
                jobs.append((t, name, str(p)))
    if "lp2" in targets and not a.no_sweep:
        for off in range(128):
            for sign in "+-":
                jobs.append(("lp2", "phi(prime) offset sweep", f"keyskip {sign} {off} : phi(prime(n))"))
    jobs.sort(key=lambda j: (j[0] != "lp2", "V-DELETE" not in j[2]))       # longest first
    t0 = time.time()
    import multiprocessing as mp
    stream = open(a.out + "l", "w")                       # rows stream to <out>l (JSONL) as they finish
    with mp.get_context("fork").Pool(a.workers, initializer=_init) as pool:
        rows = []
        for i, r in enumerate(pool.imap_unordered(_job, jobs, chunksize=1)):
            rows.append(r)
            stream.write(json.dumps(r) + "\n")
            stream.flush()
            if i % 50 == 0:
                print(f"{i}/{len(jobs)}  {time.time() - t0:.0f}s", flush=True)
    summary = {}
    for t in targets:
        rs = [r for r in rows if r["target"] == t and r["excess"] > -math.inf]
        if not rs:
            continue
        best = max(rs, key=lambda r: r["excess"])
        summary[t] = {"programs": len([r for r in rows if r["target"] == t]), "valid": len(rs),
                      "best_excess": best["excess"], "best_program": best["program"],
                      "crossed_20": sum(r["excess"] >= 20 for r in rs)}
        print(f"{t:6s} programs {summary[t]['programs']:4d}  best excess {best['excess']:10.1f}  {best['program']}"
              f"   (>= 20: {summary[t]['crossed_20']})")
    json.dump({"summary": summary, "rows": rows, "seconds": round(time.time() - t0)}, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()

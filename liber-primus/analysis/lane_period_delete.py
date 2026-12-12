"""Periodic keys under deletion, tested where the lag spectrum has no power.

Lane 29 measured the hole: a period-8 key under V-DELETE reads z = +2.45 against a bar of 3.66,
so "no periodic key up to 200" is keyskip-only.  The fix is not a better lag test -- deletion
destroys the alignment a lag test needs -- but the zero-freedom decoder of lane 25, whose
statistic is the coincidence of the *recovered visible text*.  There the periodicity shows up
the way it must: if the key is periodic and the deletion rule is right, the plaintext comes back
and its IoC is ~0.06 instead of 1/29.

Lane 25 swept 39 key families, none of which was periodic beyond period 1 (the constant shifts).
This lane adds periods 2..60 plus every multiple of 8 and 13 up to 200, and re-checks the
control before reading LP2.

Control required first: a period-8 key planted under a structured rule must come back at
IoC ~0.06 with the true key and ~0.0345 with a wrong one.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lane_delete_rules as L  # noqa: E402

N = 29


def periodic(m, need, f=lambda t: (t * 3 + 1) % 29):
    return [f(i % m) for i in range(need)]


def families(need):
    out = []
    for m in range(2, 61):
        out.append((f"period{m}", periodic(m, need)))
    for base in (8, 13):
        for k in range(2, 200 // base + 1):
            m = base * k
            if m > 60:
                out.append((f"period{m}", periodic(m, need)))
    return out


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "plants"
    argv = list(sys.argv)
    ln = int(argv[2]) if len(argv) > 2 else 12956
    rng = random.Random(20261216)
    # Pointer-only rules.  The control showed why: a rule that reads the key VALUE can turn a
    # wrong periodic key into a near-constant stream by decimating on its values, which keeps the
    # plaintext's coincidence and makes the wrong arm score like the right one (0.0588 vs 0.0588).
    # Decimation by position cannot do that, so the wrong period stays at 1/29.
    R = [(n, pr) for n, pr in L.rules() if n.startswith("j%") or n == "keep-all"]

    if mode == "plants":
        src = L.lc.english_stream(6000)
        rname = "j%5==2"
        pred = dict(R)[rname]
        P = src[:1200]
        K = periodic(8, 4800)
        C, truth = L.encode_rule(P, K, pred)
        WK = periodic(7, 4800)
        for tag, Kx in (("true period 8", K), ("wrong period 7", WK)):
            scored = sorted(((L.ioc(L.decode_rule(C, Kx, pr)), nm) for nm, pr in R), reverse=True)
            hit = [x for x in scored if x[1] == rname][0]
            print(f"  plant |C|={len(C)} {tag:15s} best {scored[0][0]:.4f} ({scored[0][1]}), "
                  f"true rule {rname} IoC {hit[0]:.4f}", flush=True)
        return

    pages = L.lc.pages_unsolved()
    C = [x for pg in pages for x in pg][:ln]
    need = len(C) + 8 * len(C)
    res = []
    for name, K in families(need):
        best = max(((L.ioc(L.decode_rule(C, K, pr)), rn) for rn, pr in R))
        res.append((best[0], name, best[1]))
    res.sort(reverse=True)
    print(f"LP2 {len(C)} runes, {len(families(need))} periodic families x {len(R)} rules")
    for v, name, rn in res[:6]:
        print(f"  {name:10s} best IoC {v:.4f} via {rn}", flush=True)
    null = []
    for _ in range(40):
        K = [rng.randrange(N) for _ in range(need)]
        null.append(max(L.ioc(L.decode_rule(C, K, pr)) for _, pr in R))
    null.sort()
    mu = sum(null) / len(null)
    sd = (sum((v - mu) ** 2 for v in null) / (len(null) - 1)) ** 0.5
    # A sigma bar is meaningless here: under a uniform key the decoded text is uniform-multinomial,
    # and for a uniform multinomial Sum(c^2) is nearly deterministic -- measured sd 2.5e-5 against
    # 4.3e-4 for a binomial of the same size.  Any 1e-4 wobble would read as "4 sigma".  The bar
    # is therefore a practical one, fixed by the validated plant and the uniform value:
    #   plant (true period, true rule) 0.0588; uniform 0.0345; midpoint 0.047.
    plant, uniform = 0.0588, 1.0 / N
    bar = (plant + uniform) / 2
    print(f"  null 40 random keys x {len(R)} rules: mean {mu:.4f} sd {sd:.5f} max {null[-1]:.4f}")
    print(f"  bar: practical midpoint {bar:.4f} (plant {plant:.4f}, uniform {uniform:.4f}); "
          f"a sigma bar is degenerate here (sd {sd:.5f})")
    top = res[0]
    print(f"  VERDICT best {top[1]} {top[0]:.4f} vs bar {bar:.4f} -> "
          f"{'HIT' if top[0] > bar else 'null'}  "
          f"(sigma over null mean: {(top[0]-mu)/max(sd,1e-9):+.1f}, not used)")


if __name__ == "__main__":
    main()

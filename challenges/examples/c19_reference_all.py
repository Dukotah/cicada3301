"""C19 reference second implementation: all six targets, written from challenges/c19/specs/ only.

No repo imports (the checker refuses them). It reads one public data file, liber-primus/data/english_quadgrams.txt,
for the score. It is the worked example of what a submission looks like and the thing `--self-test` runs.

    python challenges/c19_second_impl.py challenges/examples/c19_reference_all.py
"""
import math
import os

TOK = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
       "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
PV = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103,
      107, 109]
M = 29

_Q = {}
_FLOOR = [0.0]


def _load_quadgrams():
    if _Q:
        return
    path = os.path.join("liber-primus", "data", "english_quadgrams.txt")
    counts = {}
    with open(path, encoding="ascii") as fh:
        for line in fh:
            parts = line.split()
            if len(parts) == 2:
                counts[parts[0]] = int(parts[1])
    ltot = math.log10(sum(counts.values()))
    for q, c in counts.items():
        _Q[q] = math.log10(c) - ltot
    _FLOOR[0] = math.log10(0.01) - ltot


def score(plain):
    _load_quadgrams()
    s = "".join(TOK[x] for x in plain)
    n = len(s) - 3
    if n <= 0:
        return -999.0
    fl = _FLOOR[0]
    return sum(_Q.get(s[i:i + 4], fl) for i in range(n)) / n


# ------------------------------------------------------------------ number theory
_PR = []


def primes_upto_count(count):
    """First `count` primes by a sieve of Eratosthenes (grown by doubling)."""
    global _PR
    if len(_PR) >= count:
        return _PR
    lim = max(1000, 2 * (_PR[-1] if _PR else 500))
    while True:
        sieve = bytearray([1]) * (lim + 1)
        sieve[0:2] = b"\x00\x00"
        for i in range(2, int(lim ** 0.5) + 1):
            if sieve[i]:
                sieve[i * i::i] = bytearray(len(sieve[i * i::i]))
        pr = [i for i in range(lim + 1) if sieve[i]]
        if len(pr) >= count:
            _PR = pr
            return _PR
        lim *= 2


def factorize(n):
    """Prime factorization {p: e} by trial division over the sieve (n up to ~1e9 here)."""
    f = {}
    for p in primes_upto_count(2000):
        if p * p > n:
            break
        while n % p == 0:
            f[p] = f.get(p, 0) + 1
            n //= p
    if n > 1:
        # remaining cofactor: prime if below the square of the largest sieve prime used
        f[n] = f.get(n, 0) + 1
    return f


def phi(n):
    r = 1
    for p, e in factorize(n).items():
        r *= (p - 1) * p ** (e - 1)
    return r


def carmichael(n):
    if n == 1:
        return 1
    out = 1
    for p, e in factorize(n).items():
        if p == 2:
            v = 1 if e == 1 else 2 if e == 2 else 2 ** (e - 2)
        else:
            v = (p - 1) * p ** (e - 1)
        out = out * v // math.gcd(out, v)
    return out


# ------------------------------------------------------------------ R11-N1
def _digit_root_like(x):
    while x >= 10:
        x = sum(int(d) for d in str(x))
    return x


def _keyfn(name, run):
    if name == "mod29":
        return run % M
    if name == "totient":
        return (run - 1) % M if run > 0 else 0
    return _digit_root_like(run) % M


def _n1_unit(unit, source, f, sign):
    run = 0
    out = []
    for c in unit:
        k = _keyfn(f, run)
        p = (c - sign * k) % M
        out.append(p)
        run += PV[p] if source == "pt" else PV[c]
    return out


def n1(key, ct):
    rev = key["dir"] == "rev"
    if key["mode"] == "continuous":
        stream = [x for pg in ct[:55] for x in pg]
        units = [stream[::-1] if rev else stream]
    else:
        units = [pg[::-1] if rev else pg for pg in ct[:55]]
    plain = []
    for u in units:
        plain.extend(_n1_unit(u, key["source"], key["f"], key["sign"]))
    return plain


# ------------------------------------------------------------------ R11-N5
_KS = {}


def _n5_ks(gen, c):
    ck = (gen, tuple(c) if gen.endswith("_RI") else len(c))
    if ck in _KS:
        return _KS[ck]
    n = len(c)
    pr = primes_upto_count(n + 5)[:n]
    if gen == "phi_phi_prime":
        ks = [phi(phi(p)) for p in pr]
    elif gen == "lambda_prime":
        ks = [carmichael(p) for p in pr]
    elif gen in ("phi_runsum", "phiphi_runsum", "lambda_runsum"):
        ks, s = [], 0
        for p in pr:
            s += p
            ks.append(phi(s) if gen == "phi_runsum" else phi(phi(s)) if gen == "phiphi_runsum" else carmichael(s))
    elif gen == "phi_primeindex":
        ks = [phi(i + 1) for i in range(n)]
    elif gen == "phi_phi_prime_RI":
        ks = [phi(phi(PV[x])) for x in c]
    elif gen == "phi_runsum_RI":
        ks, s = [], 0
        for x in c:
            s += PV[x]
            ks.append(phi(s))
    else:
        raise ValueError(gen)
    _KS[ck] = ks
    return ks


def n5(key, ct):
    c = [x for pg in ct[:55] for x in pg][:1500]
    ks = _n5_ks(key["gen"], c)
    return [(c[i] + key["sign"] * (ks[i] + key["offset"])) % M for i in range(len(c))]


# ------------------------------------------------------------------ R26-C
def r26(key, ct):
    c = [x for pg in ct[:55] for x in pg][:240]
    st, g = key["start"], key["gen"]
    if g == "totient":
        ks = [phi(2 + st + i) % M for i in range(240)]
    else:
        pr = primes_upto_count(st + 240 + 5)
        ks = [(pr[st + i] - (1 if g == "prime_totient" else 0)) % M for i in range(240)]
    return [(c[i] + key["sign"] * ks[i]) % M for i in range(240)]


# ------------------------------------------------------------------ R44-W2C6
def w2c6(key, ct):
    w = list(ct[49])
    if key["dir"] == "rev":
        w.reverse()
    s = key["s"]
    return [(key["a"] * w[i] + s[i % len(s)]) % M for i in range(len(w))]


# ------------------------------------------------------------------ R44-W2C2
_REL = {"sub": (1, -1), "add": (1, 1), "negadd": (-1, -1)}


def pairs(key, ct):
    K = list(ct[key["key_page"]])
    if key["dir"] == "rev":
        K.reverse()
    C = ct[key["ct_page"]]
    o = key["off"]
    L = min(len(C), len(K) - o)
    ej, ei = _REL[key["rel"]]
    return [(ej * C[t] + ei * K[o + t] + key["shift"]) % M for t in range(L)]


def canon_key(key, ct):
    canon = [x for pg in ct for x in pg]
    C = ct[key["ct_page"]]
    o = key["off"]
    ej, ei = _REL[key["rel"]]
    return [(ej * C[t] + ei * canon[o + t] + key["shift"]) % M for t in range(len(C))]


IMPL = {"R11-N1-NUMBER-CHANNEL": n1, "R11-N5-NUMBER-CHANNEL": n5, "R26-C-SEMANTIC-SEED-ZOO": r26,
        "R44-W2C6-P49-CLASSICAL": w2c6, "R44-W2C2-PAGE-PAIRS": pairs, "R44-W2C2-CANON-AS-KEY": canon_key}


def run(row_id, keys, ciphertext):
    if row_id not in IMPL:
        raise NotImplementedError(row_id)
    out = []
    for k in keys:
        p = IMPL[row_id](k, ciphertext)
        out.append({"plain_idx": p, "score": score(p)})
    return out

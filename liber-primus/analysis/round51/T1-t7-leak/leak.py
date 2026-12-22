"""Q2: natural leak, predicted D, unigram chi2 and lag-1 non-zero-difference profile of candidate procedures
(literal encoders on letter-wise English), then the pre-registered LLR profile test of LP2 vs a multinomial null."""
import json, sys, time, numpy as np, t1lib as T
from lp.gematria import PRIMES
X = T.X; N = 29; n = T.NLP2
rng = np.random.default_rng(5252)
S = int(sys.argv[1]) if len(sys.argv) > 1 else 200        # streams per candidate
CORP = ["moby", "pride", "war", "kjv"]
WORDS = {c: X.corpus_words(c, digraphs=False) for c in CORP}
LAT = {}   # Latin letter streams for K5 (letters A-Z -> 0..25), word lengths letter-wise
def pt_window():
    W = WORDS[CORP[rng.integers(4)]]
    pt, wl, _ = X.window(W, n, rng)
    return pt.astype(np.int64), X.starts_from_lens(wl, n), wl

def nr_key(m, M):  # no-repeat key stream over 0..M-1
    k = rng.integers(0, M - 1, m); out = np.empty(m, np.int64); last = rng.integers(M)
    for i in range(m):
        v = k[i] + (k[i] >= last); out[i] = v; last = v
    return out

def enc(pt, ws, key, rel, reset=True, mod=N, cfun=lambda p, k: (p - k) % N):
    """generic key-skip encoder: emit c=cfun(p,k); skip key while rel(c, last_state) says 'repeat'.
    state = (c, p, k). Filter cleared at true word starts if reset."""
    c = np.empty(len(pt), np.int64); j = 0; last = None
    for i in range(len(pt)):
        if reset and ws[i]: last = None
        p = int(pt[i])
        while True:
            k = int(key[j]); j += 1; v = cfun(p, k)
            if last is None or not rel(v, p, k, last): break
        c[i] = v % N if mod == N else v; last = (v, p, k)
    return c

PR = np.array(PRIMES)
def cand(name):
    pt, ws, wl = pt_window(); m = 4 * n
    eqc = lambda v, p, k, L: v == L[0]
    if name == "K0_M3L":            return enc(pt, ws, rng.integers(0, N, m), eqc)
    if name == "K1_keyNR_M3L":      return enc(pt, ws, nr_key(m, N), eqc)
    if name == "K1b_keyNR_M3L_k-p": return enc(pt, ws, nr_key(m, N), eqc, cfun=lambda p, k: (k - p) % N)
    if name == "K1c_keyNR_only":    return (pt - nr_key(n, N)) % N
    if name == "K2_byte_filter_v":
        v = enc(pt, ws, rng.integers(0, 256, m), eqc, reset=False, mod=0, cfun=lambda p, k: p + k); return v % N
    if name == "K2b_bytekey_mod29_M3L": return enc(pt, ws, rng.integers(0, 256, m) % N, eqc)
    if name == "K2c_filter_mod256":
        v = enc(pt, ws, rng.integers(0, 256, m), eqc, reset=False, mod=0, cfun=lambda p, k: (p + k) % 256); return v % N
    if name == "K3a_prime_mod29_M3L":
        return enc(pt, ws, rng.integers(0, N, m), lambda v, p, k, L: PR[v] % 29 == PR[L[0]] % 29)
    if name == "K3b_prime_value_noreset":
        return enc(pt, ws, rng.integers(0, N, m), lambda v, p, k, L: PR[v] == PR[L[0]], reset=False)
    if name.startswith("K4_insert_uniform_r"):
        r = float(name.split("_r")[1]); base = enc(pt, ws, rng.integers(0, N, m), eqc, reset=False)
        out = []
        for x in base:
            out.append(x)
            if rng.random() < r: out.append(rng.integers(N))
        return np.array(out[:n])
    if name == "K4b_insert_F_r0.05":
        base = enc(pt, ws, rng.integers(0, N, m), eqc, reset=False); out = []
        for x in base:
            out.append(x)
            if rng.random() < 0.05: out.append(0)
        return np.array(out[:n])
    if name in ("K5_latin26_letterwise", "K5b_latin26_digraph"):
        # Latin Vigenere mod 26 with Latin no-repeat (uniform key: plaintext-independent law), then transliterate
        lat = []; last = -1
        for i in range(n):
            if ws[i]: last = -1
            while True:
                v = int(rng.integers(26))
                if v != last: break
            lat.append(v); last = v
        A = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; out = []; pos = 0
        for L in wl:
            w = "".join(A[x] for x in lat[pos:pos + L]); pos += L
            out += X.word_to_runes(w, digraphs=(name == "K5b_latin26_digraph"))
        return np.array(out[:n])
    if name == "K6_picker_m36":
        out = []; last = -1
        while len(out) < n:
            v = int(rng.integers(36))
            if v == last: continue
            last = v
            if v < N: out.append(v)
        return np.array(out)
    if name == "K7_keyblock5":
        bs = np.zeros(n, bool); bs[::5] = True
        return enc(pt, bs, rng.integers(0, N, m), eqc)
    raise KeyError(name)

CANDS = ["K0_M3L", "K1_keyNR_M3L", "K1b_keyNR_M3L_k-p", "K1c_keyNR_only", "K2_byte_filter_v", "K2b_bytekey_mod29_M3L",
         "K2c_filter_mod256", "K3a_prime_mod29_M3L", "K3b_prime_value_noreset", "K4_insert_uniform_r0.05",
         "K4_insert_uniform_r0.1", "K4_insert_uniform_r0.2", "K4b_insert_F_r0.05", "K5_latin26_letterwise",
         "K5b_latin26_digraph", "K6_picker_m36", "K7_keyblock5"]

def prof(c):
    d = (c[1:] - c[:-1]) % N; return np.bincount(d, minlength=N)

ct = X.lp2()["ct"]; obs = prof(ct); nz = obs[1:]
out = dict(LP2=dict(D=int(obs[0]), nz=nz.tolist(), uni_chi=float(((np.bincount(ct, minlength=N) - n / N) ** 2 / (n / N)).sum())))
e = nz.sum() / 28; out["LP2"]["flat_chi2"] = float(((nz - e) ** 2 / e).sum())
t0 = time.time(); res = {}
for k in CANDS:
    Ds, U, P = [], [], np.zeros(N)
    for s in range(S):
        c = cand(k); pr = prof(c); Ds.append(int(pr[0])); P += pr
        U.append(float(((np.bincount(c, minlength=N) - len(c) / N) ** 2 / (len(c) / N)).sum()))
    Ds = np.array(Ds); pi = P[1:] / P[1:].sum()
    res[k] = dict(D_mean=float(Ds.mean()), D_q005=float(np.quantile(Ds, .005)), D_q995=float(np.quantile(Ds, .995)),
                  leak=float(Ds.mean() / (12955 / 29)), uni_chi_mean=float(np.mean(U)), uni_chi_q995=float(np.quantile(U, .995)),
                  pi=pi.tolist(), n_diffs=int(P[1:].sum()), max_dev=float(np.abs(pi * 28 - 1).max()),
                  pi_sd_expected_flat=float(np.sqrt((1 / 28) * (27 / 28) / P[1:].sum()) * 28))
    print(k, {a: round(b, 3) for a, b in res[k].items() if a not in ("pi",)}, "%.0fs" % (time.time() - t0), flush=True)
out["cands"] = res
json.dump(out, open("leak_results.json", "w"), indent=1)

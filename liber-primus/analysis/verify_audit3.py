"""Verification of the third external audit's checkable claims, before any verdict."""
import hashlib, importlib.util, math, os, sys, random
sys.path.insert(0, os.getcwd())
import lane_continuous2 as lc

N = 29
pages = lc.pages_unsolved()
C = [x for pg in pages for x in pg]
print("n =", len(C), "pages(segs) =", len(pages))

# 1. object pin claimed: sha256 over COMMA-joined indices
comma = ",".join(str(x) for x in C).encode()
print("sha256 comma-joined :", hashlib.sha256(comma).hexdigest())
print("claimed             : 023312066df471005264b9cbe7997cb77d2a9a6a2dc9b3316d22674023af1585")
print("match               :", hashlib.sha256(comma).hexdigest() ==
      "023312066df471005264b9cbe7997cb77d2a9a6a2dc9b3316d22674023af1585")

# 2. doublet sites and T7: lag-1 autocorrelation of inter-doublet gaps
sites = [i for i in range(1, len(C)) if C[i] == C[i - 1]]
gaps = [sites[i] - sites[i - 1] for i in range(1, len(sites))]
def ac1(x):
    m = sum(x) / len(x)
    num = sum((x[i] - m) * (x[i - 1] - m) for i in range(1, len(x)))
    den = sum((v - m) ** 2 for v in x)
    return num / den
t7 = ac1(gaps)
print(f"\ndoublets {len(sites)}  gaps {len(gaps)}  mean gap {sum(gaps)/len(gaps):.1f}  ac1 {t7:+.4f}")
print("first sites", sites[:6], " largest gaps", sorted(gaps)[-3:])

rng = random.Random(3301)
null = []
for _ in range(4000):
    sh = C[:]
    rng.shuffle(sh)
    st = [i for i in range(1, len(sh)) if sh[i] == sh[i - 1]]
    g = [st[i] - st[i - 1] for i in range(1, len(st))]
    if len(g) > 3:
        null.append(ac1(g))
null.sort()
mu = sum(null) / len(null)
sd = (sum((v - mu) ** 2 for v in null) / (len(null) - 1)) ** 0.5
z = (t7 - mu) / sd
print(f"iid null (shuffled, 4000 reps): mean {mu:+.4f} sd {sd:.4f}  z {z:+.2f}  "
      f"one-sided p {(1 - 0.5*(1+math.erf(abs(z)/math.sqrt(2)))):.5f}")

# 3. suppression fraction and its SE
s = 1 - len(sites) / (len(C) - 1)
se = math.sqrt(s * (1 - s) / (len(C) - 1))
print(f"\nsuppression {s:.4f}  binomial SE {se:.4f}  95% CI half-width {1.96*se:.4f}")

# 4. page lengths: where does the within-page spectrum have no comparisons?
lens = [len(p) for p in pages]
print(f"\npage lens: min {min(lens)} max {max(lens)} mean {sum(lens)/len(lens):.1f}")
for m in (150, 200, 240, 260, 277):
    comps = sum(max(0, L - m) for L in lens)
    print(f"  m={m:4d}: within-page comparisons {comps}")

# 5. lam formula vs matrix power
A = (1 - s) / N
B = (1 - s) / N + s / (N - 1)
lam = A - B
print(f"\nA {A:.6f} B {B:.6f} lam {lam:.6f}")
T = [[A if i == j else B for j in range(N)] for i in range(N)]
def matvec(v):
    return [sum(T[i][j] * v[j] for j in range(N)) for i in range(N)]
v = [0.0] * N
v[0] = 1.0
for k in range(1, 6):
    v = matvec(v)
    pred = 1 / N + (1 - 1 / N) * (lam ** k)
    print(f"  lag {k}: rate {v[0]:.8f}  closed form {pred:.8f}  diff {abs(v[0]-pred):.2e}")
excess2 = (1 / N + (1 - 1 / N) * lam ** 2) - 1 / N
n = len(C)
print(f"  excess at lag 2 = {excess2:.6f}; z at n={n} = {excess2*n**0.5/ (1/N):.2f}  (their claim 0.50)")
print(f"  n for 3 sigma = {(3/(excess2/(1/N)))**2:.0f}  5 sigma = {(5/(excess2/(1/N)))**2:.0f}")

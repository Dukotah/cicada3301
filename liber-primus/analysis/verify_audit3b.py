"""Second pass: the correct arithmetic, plus the null T7 needs and the skip-completeness check."""
import math, os, random, sys
sys.path.insert(0, os.getcwd())
import lane_continuous2 as lc
N = 29
pages = lc.pages_unsolved()
C = [x for pg in pages for x in pg]
n = len(C)
sites = [i for i in range(1, n) if C[i] == C[i - 1]]
d = len(sites) / (n - 1)                      # printed doublet rate
s_hat = 1 - N * d                             # coin-model anti-repeat probability
print(f"doublet rate {d:.6f}  ->  s = 1 - N*rate = {s_hat:.4f}")
sd_rate = math.sqrt(d * (1 - d) / (n - 1))
print(f"SD of the rate {sd_rate:.6f};  SD of s = N*sd = {N*sd_rate:.4f}  "
      f"(audit says 0.0207; the brief's 0.047 is x{0.047/(N*sd_rate):.2f} this)")
print(f"95% CI half-width for s = {1.96*N*sd_rate:.4f}")

# T7 under the site-matched null the audit uses: 86 positions drawn uniformly
def ac1(x):
    m = sum(x)/len(x)
    return sum((x[i]-m)*(x[i-1]-m) for i in range(1, len(x))) / sum((v-m)**2 for v in x)
gaps = [sites[i]-sites[i-1] for i in range(1, len(sites))]
obs = ac1(gaps)
rng = random.Random(11)
null = []
for _ in range(4000):
    st = sorted(rng.sample(range(1, n), len(sites)))
    g = [st[i]-st[i-1] for i in range(1, len(st))]
    null.append(ac1(g))
null.sort()
mu = sum(null)/len(null)
sd = (sum((v-mu)**2 for v in null)/(len(null)-1))**0.5
print(f"\nT7 observed ac1 {obs:+.4f}; uniform-site null mean {mu:+.4f} sd {sd:.4f} "
      f"-> z {(obs-mu)/sd:+.2f}  (audit: -0.011 +- 0.106, z +3.69)")
print(f"   p one-sided {(1-0.5*(1+math.erf(abs((obs-mu)/sd)/math.sqrt(2)))):.2e}")

# lambda / lag-2 floor with the correct s
A = (1-s_hat)/N
B = A + s_hat/(N-1)
lam = A-B
excess = (1-1/N)*(lam**2)
p0 = 1/N
sd_bin = math.sqrt(p0*(1-p0)/n)
print(f"\nA {A:.6f} B {B:.6f} lam {lam:.6f}  (audit -0.028821)")
print(f"lag-2 excess {excess:.6f}  sd of a rate at n={n}: {sd_bin:.6f}  z {excess/sd_bin:.2f} (audit 0.50)")
for z in (3, 5):
    print(f"  n for {z} sigma = {(z*math.sqrt(p0*(1-p0))/excess)**2:,.0f}")

# does the printed corpus carry word boundaries at all?
raw = os.path.join(os.path.dirname(os.getcwd()), "data")
print("\nword-boundary sources:")
for cand in ("krisyotam_runes.txt", "data/krisyotam_runes.txt"):
    p = os.path.join(os.getcwd(), cand)
    if os.path.exists(p):
        txt = open(p, encoding="utf-8", errors="replace").read()
        print(f"  {cand}: {len(txt)} chars, spaces {txt.count(' ')}, "
              f"newlines {txt.count(chr(10))}, dots {txt.count('.')}")

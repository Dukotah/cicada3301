from functools import lru_cache
from itertools import accumulate, chain, islice
from math import gcd, isqrt, log10
from pathlib import Path

TOKENS = 'F U TH O R C G W H N I J EO P X S T B E M L NG OE D A AE Y IA EA'.split()
N5 = 'R11-N5-NUMBER-CHANNEL'
P49 = 'R44-W2C6-P49-CLASSICAL'
GENERATORS = ('phi_phi_prime','lambda_prime','phi_runsum','phiphi_runsum',
              'lambda_runsum','phi_primeindex','phi_phi_prime_RI','phi_runsum_RI')

def primes():
    yield 2
    seen = [2]
    n = 3
    while True:
        if all(n % q for q in seen if q <= isqrt(n)):
            seen.append(n)
            yield n
        n += 2

@lru_cache(maxsize=None)
def phi_lambda(n):
    remaining = n
    phi = n
    lam = 1
    for q in primes():
        if q * q > remaining:
            break
        if remaining % q:
            continue
        power = 1
        while remaining % q == 0:
            remaining //= q
            power *= q
        phi -= phi // q
        local = power // 4 if q == 2 and power >= 8 else power - power // q
        lam = (lam * local) // gcd(lam, local)
    if remaining != 1:
        phi -= phi // remaining
        local = remaining - 1
        lam = (lam * local) // gcd(lam, local)
    return phi, lam

def phi(n):
    return phi_lambda(n)[0]

def build_stream(cipher, gen):
    p = tuple(islice(primes(), max(29, len(cipher))))
    s = p[:len(cipher)]
    if gen == 'phi_phi_prime': return [phi(n-1) for n in s]
    if gen == 'lambda_prime': return [n-1 for n in s]
    if gen == 'phi_runsum': return [phi(n) for n in accumulate(s)]
    if gen == 'phiphi_runsum': return [phi(phi(n)) for n in accumulate(s)]
    if gen == 'lambda_runsum': return [phi_lambda(n)[1] for n in accumulate(s)]
    if gen == 'phi_primeindex': return [phi(i) for i in range(1, len(cipher)+1)]
    if gen == 'phi_phi_prime_RI': return [phi(p[c]-1) for c in cipher]
    if gen == 'phi_runsum_RI': return [phi(n) for n in accumulate(p[c] for c in cipher)]
    raise ValueError(gen)

def transform_page(page, key):
    page = page if key['dir'] == 'fwd' else page[::-1]
    shifts = key['s']
    return [(key['a']*c + shifts[i % len(shifts)]) % 29 for i,c in enumerate(page)]

@lru_cache(maxsize=1)
def scoring_table():
    rel = Path('liber-primus/data/english_quadgrams.txt')
    roots = (Path.cwd(), *Path(__file__).resolve().parents)
    f = next((r/rel for r in roots if (r/rel).is_file()), None)
    if f is None:
        raise FileNotFoundError(rel)
    counts = {q:int(c) for q,c in (line.split() for line in f.read_text(encoding='ascii').splitlines() if line.strip())}
    z = log10(sum(counts.values()))
    return {q:log10(c)-z for q,c in counts.items()}, log10(.01)-z

def score(plain, table):
    s = ''.join(TOKENS[c] for c in plain)
    m = len(s)-3
    if m <= 0: return -999.
    probs, floor = table
    return sum(probs.get(s[i:i+4], floor) for i in range(m))/m

def run(row_id, keys, ciphertext):
    if row_id not in (N5,P49): raise NotImplementedError(row_id)
    table = scoring_table()
    replies = []
    streams = {}
    prefix = list(islice(chain.from_iterable(ciphertext[:55]), 1500)) if row_id == N5 else None
    for k in keys:
        if row_id == N5:
            g = k['gen']
            if g not in streams: streams[g] = build_stream(prefix, g)
            out = [(c+k['sign']*(v+k['offset']))%29 for c,v in zip(prefix,streams[g])]
        else:
            out = transform_page(ciphertext[49], k)
        replies.append({'plain_idx': out, 'score': score(out, table)})
    return replies


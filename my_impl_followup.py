"""C19 follow-up: spec-only implementations for two running-key rows."""
from functools import lru_cache
from math import log10
from pathlib import Path

CANON = 'R44-W2C2-CANON-AS-KEY'
TOKENS = 'F U TH O R C G W H N I J EO P X S T B E M L NG OE D A AE Y IA EA'.split()
SIGNS = {'sub': (1, -1), 'add': (1, 1), 'negadd': (-1, -1)}

@lru_cache(maxsize=1)
def table():
    data = Path('liber-primus/data/english_quadgrams.txt')
    counts = dict((q, int(n)) for q, n in (line.split() for line in data.read_text(encoding='ascii').splitlines() if line.strip()))
    z = log10(sum(counts.values()))
    return {q:log10(n)-z for q,n in counts.items()}, -2-z

def score(plain, model):
    s = ''.join(TOKENS[i] for i in plain)
    if len(s) < 4:
        return -999.0
    counts, floor = model
    return sum(counts.get(s[t:t+4], floor) for t in range(len(s)-3))/(len(s)-3)

def decode_canon(k,pages,canon):
    ct = pages[k['ct_page']]
    start=k['off']; end=start+len(ct)
    if start<0 or end>len(canon):
        raise ValueError('offset would truncate the key')
    a,b=SIGNS[k['rel']]
    return [(a*c+b*q+k['shift'])%29 for c,q in zip(ct,canon[start:end])]

def decode_pair(k, pages):
    ct = pages[k['ct_page']]
    rp = pages[k['key_page']]
    if k['dir'] == 'rev':
        rp = rp[::-1]
    a,b = SIGNS[k['rel']]
    return [(a*c+b*q+k['shift']) % 29 for c,q in zip(ct,rp[k['off']:])]

PAIRS = 'R44-W2C2-PAGE-PAIRS'

def run(row_id, keys, ciphertext):
    if row_id == CANON:
        book = [rune for page in ciphertext for rune in page]
        outs = (decode_canon(k, ciphertext, book) for k in keys)
    elif row_id == PAIRS:
        outs = (decode_pair(k, ciphertext) for k in keys)
    else:
        raise NotImplementedError(row_id)
    model = table()
    return [{'plain_idx': plaintext, 'score': score(plaintext, model)} for plaintext in outs]

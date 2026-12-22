import sys
sys.path.insert(0, r'C:/Users/dukot/projects/cicada3301/liber-primus/src')
from lp.gematria import RUNE_TO_IDX, TRANSLIT, PRIMES
PATH = r'C:/Users/dukot/projects/cicada3301/liber-primus/data/krisyotam_runes.txt'
def raw(): return open(PATH, encoding='utf8').read()
def pages():
    return raw().split('%')
def idx(s): return [RUNE_TO_IDX[c] for c in s if c in RUNE_TO_IDX]
def tr(ix): return ''.join(TRANSLIT[i] for i in ix)
def words(page):
    import re
    out=[]
    for w in re.split(r'[^\u16a0-\u16ff]+', page):
        if w: out.append(idx(w))
    return out

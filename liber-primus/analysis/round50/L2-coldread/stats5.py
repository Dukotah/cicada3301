import sys, json, re, math
sys.path.insert(0,'.')
from lpload import *
from english import *
import numpy as np
from collections import Counter
P=pages()[:55]
Wd=[w for p in P for w in words(p)]
def chi(v):
    c=np.bincount(v,minlength=29); e=len(v)/29; return round(((c-e)**2/e).sum(),1), len(v)
print('1-rune words', chi([w[0] for w in Wd if len(w)==1]), Counter(TRANSLIT[w[0]] for w in Wd if len(w)==1).most_common(6))
print('word first', chi([w[0] for w in Wd if len(w)>1]))
print('word last', chi([w[-1] for w in Wd if len(w)>1]))
print('2-rune words first', chi([w[0] for w in Wd if len(w)==2]), 'second', chi([w[1] for w in Wd if len(w)==2]))
print('2-rune word diff', chi([(w[1]-w[0])%29 for w in Wd if len(w)==2]))
print('3-rune word pattern', Counter(tuple(len(set(w))for _ in [0]) for w in Wd if len(w)==3))
# segment solved plaintext with English words via DP
txt=open(D+'moby.txt',encoding='utf8',errors='ignore').read().upper()+open(D+'pride.txt',encoding='utf8',errors='ignore').read().upper()
wc=Counter(re.findall(r'[A-Z]+',txt)); tot=sum(wc.values())
sp=json.load(open(r'C:/Users/dukot/projects/cicada3301/liber-primus/SOLVED-PAGES.json',encoding='utf8'))
# work in rune space: map words to rune tuples
rw=Counter()
for w,n in wc.items(): rw[tuple(word2runes(w))]+=n
for extra in ['CNOW','BELIEUE','THNGS','OBSCURA','MOBIUS','AETHEREAL','TOTIENT','DIUINITY','CIRCUMFERENCE','INSTAR','PILGRIM']: rw[tuple(word2runes(extra))]+=50
lens=Counter()
for pg in sp['pages']:
    r=word2runes(pg['plaintext_transliteration'])
    n=len(r); best=[0.0]+[-1e18]*n; bk=[0]*(n+1)
    for i in range(1,n+1):
        for L in range(1,min(14,i)+1):
            t=tuple(r[i-L:i]); f=rw.get(t,0)
            s=best[i-L]+(math.log(f/tot) if f else -40-L*3)
            if s>best[i]: best[i]=s; bk[i]=L
    i=n
    while i>0: lens[bk[i]]+=1; i-=bk[i]
T=sum(lens.values()); print('solved-pages word len (DP seg)', T, [round(lens[k]/T,3) for k in range(1,12)])

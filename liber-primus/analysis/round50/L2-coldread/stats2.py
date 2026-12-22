import sys, re
sys.path.insert(0,'.')
from lpload import *
import numpy as np
from collections import Counter
R=raw()
# build stream with boundary info: for each rune, record the separator chars preceding it since last rune
toks=[]; sep=''
P=R.split('%')[:55]
body='%'.join(P)
for ch in body:
    if ch in RUNE_TO_IDX:
        toks.append((RUNE_TO_IDX[ch],sep)); sep=''
    else: sep+=ch
x=np.array([t[0] for t in toks]); N=len(x)
kinds=Counter(); dbl=Counter()
for i in range(1,N):
    s=toks[i][1]
    k='within' if s=='' else ('line-only' if set(s)<=set('/\n') else ('word' if set(s)<=set('-/\n') else 'other:'+''.join(sorted(set(s)-set('/\n')))))
    kinds[k]+=1
    if x[i]==x[i-1]: dbl[k]+=1
for k in kinds: print(k, kinds[k], dbl[k], 'rate %.4f'%(dbl[k]/kinds[k]), 'exp', round(kinds[k]/29,1))
d=(x[1:]-x[:-1])%29; dc=np.bincount(d,minlength=29)
e=(N-1-dc[0])/28; print('chi excl0',((dc[1:]-e)**2/e).sum(), list(dc))
# word lengths
W=[len(w) for p in P for w in words(p)]
print('words',len(W), 'mean',np.mean(W), sorted(Counter(W).items()))
# which runes in doublets
print('doublet runes', Counter(TRANSLIT[x[i]] for i in range(1,N) if x[i]==x[i-1]).most_common())
# per page IoC & doublets
for pi,p in enumerate(P):
    a=np.array(idx(p));
    if len(a)<2: continue
    c=np.bincount(a,minlength=29); io=(c*(c-1)).sum()/(len(a)*(len(a)-1))
    db=(a[1:]==a[:-1]).sum()
    print(pi,len(a),'ioc*29=%.2f'%(io*29),'dbl',db,'exp%.1f'%((len(a)-1)/29), end=' | ')
print()

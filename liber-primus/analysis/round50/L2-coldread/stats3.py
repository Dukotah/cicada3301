import sys, json
sys.path.insert(0,'.')
from lpload import *
import numpy as np
P=pages()[:55]
x=np.array([i for p in P for i in idx(p)]); N=len(x)
# doublets with each single rune removed from stream
for r in range(29):
    y=x[x!=r]; d=(y[1:]==y[:-1]).sum(); print(TRANSLIT[r], d, end='; ')
print()
# lag scan chi2 for diffs and sums
res=[]
for L in range(1,6000):
    for nm,v in (('diff',(x[L:]-x[:-L])%29),('sum',(x[L:]+x[:-L])%29)):
        c=np.bincount(v,minlength=29); n=len(v); e=n/29
        res.append(((c-e)**2/e).sum()); 
        if ((c-e)**2/e).sum()>75: print(nm,L,round(((c-e)**2/e).sum(),1))
res=np.array(res); print('max',res.max(),'mean',res.mean())
# English rune stats from solved pages
sp=json.load(open(r'C:/Users/dukot/projects/cicada3301/liber-primus/SOLVED-PAGES.json',encoding='utf8'))

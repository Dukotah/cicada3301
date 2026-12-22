import sys, json, re
sys.path.insert(0,'.')
from lpload import *
import numpy as np
R=raw(); P=R.split('%')[:55]
x=np.array([i for p in P for i in idx(p)]); N=len(x)
def colioc(a,per):
    s=0;n=0
    for j in range(per):
        c=np.bincount(a[j::per],minlength=29); m=c.sum(); s+=(c*(c-1)).sum(); n+=m*(m-1)
    return s/n*29
pk=[(per,colioc(x,per)) for per in range(1,600)]
pk.sort(key=lambda t:-t[1]); print('top periods x',[(p,round(v,3)) for p,v in pk[:8]])
d=(x[1:]-x[:-1])%29
pk=[(per,colioc(d,per)) for per in range(1,600)]; pk.sort(key=lambda t:-t[1]); print('top periods diff',[(p,round(v,3)) for p,v in pk[:8]])
# segment-start kappa tests
body='%'.join(P)
def segs(splitter):
    out=[]
    for s in re.split(splitter, body):
        a=idx(s)
        if len(a)>=10: out.append(np.array(a))
    return out
rng=np.random.default_rng(1)
for nm,sp in [('page',r'%'),('section',r'\$'),('para',r'[&$]'),('sentence',r'[.&$%]'),('line',r'[/\n%&$]')]:
    S=segs(sp); m=0;t=0
    for i in range(len(S)):
        for j in range(i+1,len(S)):
            L=min(len(S[i]),len(S[j])); L=min(L,300)
            m+=(S[i][:L]==S[j][:L]).sum(); t+=L
    # also end-aligned
    me=0;te=0
    for i in range(len(S)):
        for j in range(i+1,len(S)):
            L=min(len(S[i]),len(S[j]),300)
            me+=(S[i][-L:]==S[j][-L:]).sum(); te+=L
    print(nm,len(S),'start-aligned kappa*29=%.3f (n=%d, z=%.2f)'%(m/t*29,t,(m-t/29)/np.sqrt(t/29*28/29)),' end-aligned %.3f z=%.2f'%(me/te*29,(me-te/29)/np.sqrt(te/29*28/29)))

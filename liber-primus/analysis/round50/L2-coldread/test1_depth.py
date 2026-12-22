import sys, json, re
sys.path.insert(0,'.')
from lpload import *
import numpy as np
P=raw().split('%')[:55]; body='%'.join(P)
x=np.array(idx(body)); N=len(x)
# positions of segment starts in rune index
def starts(pattern):
    st=[0]; n=0; pend=False
    for ch in body:
        if ch in RUNE_TO_IDX:
            if pend: st.append(n); pend=False
            n+=1
        elif re.match(pattern,ch): pend=True
    return sorted(set(st))
def kappa(st):
    st=list(st)+[N]; S=[x[st[i]:st[i+1]] for i in range(len(st)-1)]; S=[s for s in S if len(s)>=10]
    m=t=me=te=0
    for i in range(len(S)):
        for j in range(i+1,len(S)):
            L=min(len(S[i]),len(S[j]),300)
            m+=(S[i][:L]==S[j][:L]).sum(); t+=L
            me+=(S[i][-L:]==S[j][-L:]).sum(); te+=L
    return m/t*29, me/te*29
rng=np.random.default_rng(50)
out={}
for nm,pat in [('page','%'),('section',r'\$'),('para',r'[&$]'),('sentence',r'[.&$%]'),('line',r'[/\n]')]:
    st=starts(pat); real=kappa(st)
    k=len(st); R=200 if k<100 else 60
    nulls=np.array([kappa(sorted(set([0]+list(rng.choice(np.arange(1,N),k-1,replace=False))))) for _ in range(R)])
    q=np.quantile(nulls,0.995,axis=0)
    out[nm]=dict(n_segments=k,real_start=real[0],real_end=real[1],null_q995_start=q[0],null_q995_end=q[1],
        p_start=float((nulls[:,0]>=real[0]).mean()),p_end=float((nulls[:,1]>=real[1]).mean()),reps=R,
        cross=bool(real[0]>q[0] or real[1]>q[1]))
    print(nm,out[nm],flush=True)
json.dump(out,open('test1_depth.json','w'),indent=1)

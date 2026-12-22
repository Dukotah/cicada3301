import sys, json
sys.path.insert(0,'.')
from lpload import *
from english import *
import numpy as np
m=model(); rng=np.random.default_rng(7)
P=pages()[:55]
# real stats
def stats(x, wordstart):
    x=np.asarray(x); c=np.bincount(x,minlength=29); n=len(x); chi=((c-n/29)**2/(n/29)).sum()
    eq=x[1:]==x[:-1]; ws=wordstart[1:]
    return dict(chi=chi, d0=eq.mean(), d0_within=eq[~ws].mean(), d0_across=eq[ws].mean())
x=[];wsr=[]
for p in P:
    for w in words(p):
        for j,r in enumerate(w): x.append(r); wsr.append(j==0)
wsr=np.array(wsr); real=stats(x,wsr); print('real',real)
# plaintext: corpus words (offset away from start) giving same length
W=corpus_words(3_000_000)
def plain(n,off):
    out=[];ws=[]; i=off
    while len(out)<n:
        w=W[i]; i+=1
        for j,r in enumerate(w): out.append(r); ws.append(j==0)
    return np.array(out[:n]),np.array(ws[:n])
N=len(x)
def otp(p,ws,q=0.0):
    c=np.empty(N,int)
    for i in range(N):
        k=rng.integers(29); c[i]=(p[i]+k)%29
        if i and c[i]==c[i-1] and rng.random()<q:
            while c[i]==c[i-1]: c[i]=(p[i]+rng.integers(29))%29
    return c
models={
 'otp': lambda p,ws: otp(p,ws,0),
 'otp_reroll_q0.81': lambda p,ws: otp(p,ws,0.81),
 'running_key_english': lambda p,ws: (p+plain(N,500000)[0])%29,
 'plain_autokey_lag1': lambda p,ws: (p+np.r_[7,p[:-1]])%29,
 'progressive_b=7': lambda p,ws: (p+3+7*np.arange(N))%29,
 'zero_letter_NG_mult_diff': lambda p,ws: np.cumsum(((p-21)%29)*rng.integers(1,29,N))%29,
 'zero_letter_EA_mult_diff': lambda p,ws: np.cumsum(((p-28)%29)*rng.integers(1,29,N))%29,
}
res={'real':real}
for nm,f in models.items():
    S=[]
    for rep in range(40):
        p,ws=plain(N,rng.integers(0,len(W)-20000)); S.append(stats(f(p,ws),ws))
    arr={k:np.array([s[k] for s in S]) for k in S[0]}
    band={k:(float(np.quantile(v,0.005)),float(np.quantile(v,0.995))) for k,v in arr.items()}
    comp=all(band[k][0]-1e-9<=real[k]<=band[k][1]+1e-9 for k in ('chi','d0','d0_within','d0_across'))
    res[nm]=dict(band=band,compatible=comp); print(nm,comp,{k:(round(a,4),round(b,4)) for k,(a,b) in band.items()},flush=True)
json.dump(res,open('test2_doublet.json','w'),indent=1,default=float)

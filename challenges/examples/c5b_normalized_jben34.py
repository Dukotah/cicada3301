"""C5b CROSSED: normalized alternating-session marginal likelihood (Jben34, issue #30).

Contributor: Jben34 (Jad), submitted 2026-12-07 in
https://github.com/Dukotah/cicada3301/issues/30 ; developed with OpenAI GPT-6.2 under their
direction. Mirrored here verbatim from that comment (its own docstring follows this one) so the
ledger row `R48-C5B-SESSION-DETECTOR` is reproducible from the repo alone; it will be replaced by
the contributor's own PR if they file one. Do not edit the code below - it is the scored artifact.

What it does: approximates the likelihood ratio between the constant-rate null and the
alternating-rate session alternative. A dynamic program marginalizes over the initial slow/fast
state and the 15 hidden change points; generalized Gauss-Laguerre quadrature accounts for the
length-weighted normalization of the session rates; the Bernoulli doublet process is approximated
by a Poisson one on bins of 50 positions with 16 quadrature nodes. It reads nothing but the
observed doublet positions and the gate's own published parameters.

Scored by the maintainer on two sealed seeds at --streams 200 per class:
    17559429790464058818   false-win 0.045   power 0.840 (Wilson 0.783-0.884)   PASS
    1945530633613479919    false-win 0.045   power 0.870 (Wilson 0.816-0.910)   PASS
    pooled (400/class)     false-win 0.045   power 0.855 (Wilson 0.817-0.886)
On the same streams: free 3-cut change-point scan 0.595 (the published state of the art),
plug-in LR given the true boundaries 0.920, Neyman-Pearson ceiling 1.000.

Needs numpy, scipy and numba IMPORTABLE UNDER `python -I` (challenges/_sandbox.py runs isolated,
which does not see user site-packages).

    python challenges/c5b_t7_gate.py challenges/examples/c5b_normalized_jben34.py --streams 200 --seed 17559429790464058818
"""

"""Approximate conditional likelihood for alternating-rate session benchmark.
Marginalizes exact cut count and rate normalization using Gamma quadrature.
No dependence on real manuscript. Poisson continuous-time approximation to rare Bernoulli events.
"""
import numpy as np
from scipy.special import roots_genlaguerre,gammaln,logsumexp
from numba import njit
from functools import lru_cache

NAME='Normalized alternating-session marginal likelihood'
DIRECTION=1

@lru_cache(maxsize=128)
def quadrature(k,q=16):
    u,w=roots_genlaguerre(q,k-1)
    return u,np.log(w)-gammaln(k)

@lru_cache(maxsize=128)
def grid(n,width,number_cuts):
    e1=n//10;e2=n-n//10
    b=np.unique(np.r_[np.arange(0,n,width),n,e1,e2]); w=np.diff(b)
    lam=np.where((b[:-1]>=e1)&(b[:-1]<e2),number_cuts*w/(e2-e1)/2,0.)
    p=np.zeros((len(w),number_cuts+1));p[:,0]=np.exp(-lam)
    for t in range(1,number_cuts+1):
        p[:,t]=p[:,t-1]*lam/t
    return b,w,p

@njit(cache=False)
def _integrand(counts,w,probs,n,u,r0,r1,number_cuts):
    # Initial state s, cut count c.
    # Current state (s+c)%2.
    v=np.zeros((2,number_cuts+1));v[:,0]=.5
    y=np.zeros_like(v);ll=0.
    for j in range(len(w)):
        e0=np.exp(-u*(r0-1)*w[j]/n+counts[j]*np.log(r0))
        e1=np.exp(-u*(r1-1)*w[j]/n+counts[j]*np.log(r1))
        if probs[j,1]>0:
            # Half-bin transitions, with up to four changes per half.
            for half in range(2):
                y[:]=0.
                for s in range(2):
                    for c in range(number_cuts+1):
                        val=v[s,c]
                        for t in range(min(4,number_cuts-c)+1):
                            y[s,c+t]+=val*probs[j,t]
                v,y=y,v
                if half==0:
                    for s in range(2):
                        for c in range(number_cuts+1):
                            v[s,c]*=e0 if (s+c)%2==0 else e1
        else:
            for s in range(2):
                for c in range(number_cuts+1):
                    v[s,c]*=e0 if (s+c)%2==0 else e1
        scale=v.sum();v/=scale;ll+=np.log(scale)
    return ll+np.log(v[:,-1].sum())

def score_positions(p,n,width=50,q=16,contrast=1.8,number_cuts=15):
    k=len(p)
    if k==0:
        return 0.
    u,logw=quadrature(k,q)
    b,w,probs=grid(n,width,number_cuts)
    # Use event locations in increment indexing.
    # p is the zero-based first rune of each pair.
    counts=np.diff(np.searchsorted(np.asarray(p)+1,b))
    r0=1/contrast;r1=contrast
    mean=(r0+r1)/2;r0/=mean;r1/=mean
    vals=np.array([
        _integrand(counts,w,probs,n,t,r0,r1,number_cuts)
        for t in u
    ])
    prior_logp=number_cuts*np.log(number_cuts)-number_cuts-gammaln(number_cuts+1)
    return float(logsumexp(vals+logw)-prior_logp)

def statistic(x,page):
    x=np.asarray(x)
    return score_positions(np.flatnonzero(x[1:]==x[:-1]),len(x))

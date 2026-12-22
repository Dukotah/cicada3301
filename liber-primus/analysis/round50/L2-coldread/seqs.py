import math, sys, numpy as np
sys.set_int_max_str_digits(0)
from lpload import PRIMES
M=7000
P10=10**(M+30)
def _pi():
    def arctan_inv(x):
        s=t=P10//x; n=1; x2=x*x; sg=1
        while t: t//=x2; n+=2; sg=-sg; s+=sg*(t//n)
        return s
    return 4*(4*arctan_inv(5)-arctan_inv(239))
def _e():
    s=0; t=P10; k=0
    while t: s+=t; k+=1; t//=k
    return s
def digits(v): return [int(ch) for ch in str(v)[:M]]
def primes(n):
    lim=200000; sv=bytearray([1])*lim; sv[0]=sv[1]=0
    for i in range(2,int(lim**.5)+1):
        if sv[i]: sv[i*i::i]=bytearray(len(sv[i*i::i]))
    return [i for i in range(lim) if sv[i]][:n]
def build():
    pr=primes(M+10); S={}
    S['prime']=pr[:M]; S['prime_minus1']=[p-1 for p in pr[:M]]
    phi=list(range(M+2))
    for i in range(2,M+2):
        if phi[i]==i:
            for j in range(i,M+2,i): phi[j]-=phi[j]//i
    S['phi_n']=phi[1:M+1]; S['n']=list(range(M)); S['n_sq']=[i*i for i in range(M)]; S['tri']=[i*(i+1)//2 for i in range(M)]
    f=[0,1]; l=[2,1]
    while len(f)<M: f.append((f[-1]+f[-2])%29); l.append((l[-1]+l[-2])%29)
    S['fib']=f; S['lucas']=l
    S['pi_dig']=digits(_pi()); S['e_dig']=digits(_e()); S['sqrt2_dig']=digits(math.isqrt(2*P10*P10)); S['phi_dig']=digits((P10+math.isqrt(5*P10*P10))//2)
    S['3301_rep']=[int(c) for c in ('3301'*M)[:M]]
    S['prime_gap']=[pr[i+1]-pr[i] for i in range(M)]
    sig=[0]*(M+2)
    for i in range(1,M+2):
        for j in range(i,M+2,i): sig[j]+=i
    S['sigma_n']=sig[1:M+1]
    S['gem_primes_cyc']=[PRIMES[i%29] for i in range(M)]
    S['prime_sq']=[p*p for p in pr[:M]]
    def coll(n):
        c=0
        while n!=1: n= n//2 if n%2==0 else 3*n+1; c+=1
        return c
    S['collatz']=[coll(i) for i in range(1,M+1)]
    pp=primes(80000); S['prime_idx_prime']=[pp[p-1] for p in pr[:M] if p-1<len(pp)][:M]
    d=[0]*(M+2)
    for i in range(1,M+2):
        for j in range(i,M+2,i): d[j]+=1
    S['ndiv']=d[1:M+1]; S['3301n']=[3301*i for i in range(M)]
    S['pow2']=[pow(2,i,29) for i in range(M)]; S['pow3']=[pow(3,i,29) for i in range(M)]
    cs=0; a=[]
    for p in pr[:M]: cs+=p; a.append(cs)
    S['prime_cumsum']=a
    pc=[];c=0;ps=set(pr)
    for i in range(1,M+1):
        if i in ps: c+=1
        pc.append(c)
    S['prime_count']=pc
    S['phi_prime_gem']=[PRIMES[i%29]-1 for i in range(M)]
    return {k:np.array([v%29 for v in vals[:M]],dtype=np.int64) for k,vals in S.items()}
if __name__=='__main__':
    S=build(); print(len(S),{k:len(v) for k,v in S.items()}); np.savez('seqs.npz',**S)

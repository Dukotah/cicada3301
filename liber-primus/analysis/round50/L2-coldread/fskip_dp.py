"""Interrupter-aware decoder: each ciphertext F may be an interrupter (no key consumed, not scored)
or a genuine enciphered rune. Viterbi over state n = #interrupters so far, bigram scoring; best path per offset
is then re-scored with the trigram model on its decoded plaintext."""
import numpy as np
NS=12; SKIPCOST=-2.0
def dp_search(a, seq, op, BI, TRI, INV, max_off, topn=3):
    a=np.asarray(a); L=len(a); mo=min(max_off, len(seq)-L-1)
    if mo<=0: return []
    offs=np.arange(mo)
    def dec(i,n):  # plaintext at pos i with n interrupters so far, for all offsets: (mo,)
        k=seq[offs+i-n] if i-n>=0 else None
        if k is None: return None
        if op=='c-k': return (a[i]-k)%29
        if op=='k-c': return (k-a[i])%29
        return (a[i]*INV[k])%29
    NEG=-1e9
    score=np.full((NS,mo),NEG); prev=np.full((NS,mo),-1,dtype=np.int64)  # prev plaintext letter
    score[0]=0.0; choice=np.zeros((L,NS,mo),dtype=np.int8); cnt=np.zeros((NS,mo))
    for i in range(L):
        ns=np.full((NS,mo),NEG); np_=np.full((NS,mo),-1,dtype=np.int64); nc=np.zeros((NS,mo))
        for n in range(NS):
            if (score[n]<=NEG/2).all(): continue
            # genuine
            p=dec(i,n)
            if p is not None:
                add=np.where(prev[n]>=0, BI[np.maximum(prev[n],0),p], 0.0)
                s=score[n]+add; better=s>ns[n]
                ns[n]=np.where(better,s,ns[n]); np_[n]=np.where(better,p,np_[n]); nc[n]=np.where(better,cnt[n]+1,nc[n])
                choice[i,n]=np.where(better,0,choice[i,n])
            if a[i]==0 and n+1<NS:
                s=score[n]+SKIPCOST; better=s>ns[n+1]
                ns[n+1]=np.where(better,s,ns[n+1]); np_[n+1]=np.where(better,prev[n],np_[n+1]); nc[n+1]=np.where(better,cnt[n],nc[n+1])
                choice[i,n+1]=np.where(better,1,choice[i,n+1])
        score,prev,cnt=ns,np_,nc
    norm=score/np.maximum(cnt,1); best_n=np.argmax(norm,axis=0); bs=norm[best_n,offs]
    res=[]
    for j in np.argsort(-bs)[:topn]:
        n=best_n[j]; pt=[]
        for i in range(L-1,-1,-1):
            ch=choice[i,n,j]
            if ch==1: n-=1
            else:
                k=seq[j+i-n]
                pt.append(int((a[i]-k)%29 if op=='c-k' else (k-a[i])%29 if op=='k-c' else (a[i]*INV[k])%29))
        pt=np.array(pt[::-1]); ts=TRI[pt[:-2]*841+pt[1:-1]*29+pt[2:]].mean()
        res.append((float(ts),int(j),pt))
    return res

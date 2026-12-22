"""TEST 3: mathematical key streams. usage: python test3_mathkeys.py [control|real|null]"""
import sys, json, re, time
sys.path.insert(0,'.')
from lpload import *
from english import model
from fskip_dp import dp_search
import numpy as np
m=model(); TRI=m['tri'].reshape(-1); BI=m['bi']
S={k:v for k,v in np.load('seqs.npz').items()}
INV=np.array([0]+[pow(i,27,29) for i in range(1,29)])
OPS=['c-k','k-c','c*kinv']
def score_matrix(P, mask):
    # P: (O,L) plaintext candidates; mask: (L,) bool positions to score (consecutive trigram among scored positions)
    Q=P[:,mask]
    t=TRI[Q[:,:-2]*841+Q[:,1:-1]*29+Q[:,2:]]
    return t.mean(axis=1)
def search(c, L, max_off, fskip_allowed=True):
    """c: ciphertext indices (segment). returns list of (score, seq, op, variant, off)"""
    c=np.asarray(c)
    out=[]
    variants=[('rune',c[:L],None),('diff',((c[1:]-c[:-1])%29)[:L],None)]
    if fskip_allowed and (c[:L]==0).sum()>0:
        a=c[:L]
        for sn,seq in S.items():
            for op in OPS:
                r=dp_search(a,seq,op,BI,TRI,INV,max_off,topn=2)
                if r: out.append((r[0][0],sn,op,'rune_Fskip',r[0][1]))
    for vn,a,fs in variants:
        Lr=len(a)
        if fs:
            nonF=a!=0; kidx=np.cumsum(nonF)-1; kidx[~nonF]=0; mask=nonF
        else:
            kidx=np.arange(Lr); mask=np.ones(Lr,bool)
        if mask.sum()<20: continue
        for sn,seq in S.items():
            mo=min(max_off, len(seq)-kidx.max()-1)
            if mo<=0: continue
            K=seq[np.arange(mo)[:,None]+kidx[None,:]]
            for op in OPS:
                if op=='c-k': Pm=(a[None,:]-K)%29
                elif op=='k-c': Pm=(K-a[None,:])%29
                else: Pm=(a[None,:]*INV[K])%29
                sc=score_matrix(Pm,mask)
                if op=='c*kinv': sc=np.where((K[:, mask]==0).any(axis=1), -9, sc)
                j=int(np.argmax(sc)); out.append((float(sc[j]),sn,op,vn,j))
    out.sort(key=lambda t:-t[0]); return out
def segments():
    body='%'.join(raw().split('%')[:55]); x=idx(body)
    segs=[('global',0)]; n=0; pend=None; secn=0; pg=0
    for ch in body:
        if ch in RUNE_TO_IDX:
            if pend: segs.append((pend,n)); pend=None
            n+=1
        elif ch=='$': secn+=1; pend=f'section{secn}'
        elif ch=='%': pg+=1; pend=pend or f'page{pg}'
    return np.array(x), segs
if __name__=='__main__':
    mode=sys.argv[1]; rng=np.random.default_rng(3301)
    if mode=='control':
        import json as J
        sp=J.load(open(r'C:/Users/dukot/projects/cicada3301/liber-primus/SOLVED-PAGES.json',encoding='utf8'))
        from english import word2runes
        pt=np.array(word2runes(sp['pages'][2]['plaintext_transliteration']))[:150]
        res=[]
        # built-in real control: page 55 (An End) under prime_minus1 Fskip
        p55=np.array(idx(raw().split('%')[55]))
        top=search(p55,len(p55),300)[:3]; print('page55 An End top', top, flush=True); res.append(dict(case='real_page55_AnEnd',top=top[:3]))
        for t in range(6):
            sn=rng.choice(list(S)); op=OPS[rng.integers(3)]; off=int(rng.integers(0,1500)); vn=['rune','rune_Fskip','diff'][t%3]
            seq=S[sn]
            if op=='c*kinv' or sn in('3301_rep',): op='c-k'
            off=min(off,len(seq)-200)
            k=seq[off:off+150]
            if op=='c-k': cc=(pt+k)%29
            else: cc=(k-pt)%29
            if vn=='diff': c=np.concatenate([[5],(5+np.cumsum(cc))%29])
            elif vn=='rune_Fskip':
                c=list(cc); 
                for pos in sorted(rng.choice(np.arange(10,140),5,replace=False))[::-1]: c.insert(int(pos),0)
                c=np.array(c)
                # real F in cipher created by encryption would be misread; keep as is (realistic)
            else: c=cc
            top=search(c,150 if vn!='rune_Fskip' else 155,2000)[:3]
            ok= top[0][0]>-2.6 and top[0][1]==sn and top[0][2]==op and top[0][3]==vn
            print('planted',sn,op,vn,off,'->',top[0],'OK' if ok else 'MISS',flush=True)
            res.append(dict(planted=[sn,op,vn,off],top=top[:3],ok=bool(ok)))
        json.dump(res,open('test3_control.json','w'),indent=1)
    else:
        x,segs=segments(); out=[]; t0=time.time()
        reps = 1 if mode=='real' else 2
        for name,st in segs:
            Lseg=1000 if name=='global' else (150 if name.startswith('section') else 100)
            seg=x[st:st+Lseg+6]
            for r in range(reps):
                c=seg.copy()
                if mode=='null': rng.shuffle(c)
                top=search(c,Lseg,3000 if name!='global' else 2000)[:5]
                out.append(dict(seg=name,start=st,rep=r,top=top))
            print(name, st, out[-1]['top'][0], round(time.time()-t0), flush=True)
        json.dump(out,open(f'test3_{mode}.json','w'),indent=1)

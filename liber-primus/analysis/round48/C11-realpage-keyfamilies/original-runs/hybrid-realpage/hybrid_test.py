import sys,os,random,multiprocessing as mp
os.chdir('DATA/Dukotah_cicada3301'); sys.path.insert(0,'challenges'); sys.path.insert(0,'challenges/examples')
import c11_alt_constructions as X, _heavy as H
def enc_hybrid(P,K,rng,mod,delete):
    out=[];truth=[];j=0;cp=None
    for p in P:
        if p==0 and rng.random()<0.5: c=0                      # unencrypted F, key does not advance
        else:
            c=(p+K[j])%mod; j+=1
            while c==cp and rng.random()<0.813: c=(p+K[j])%mod; j+=1
        cp=c
        if delete and rng.random()<0.187: continue
        if c<29:
            out.append(c)
            if p<29: truth.append(p)
    return out,truth
def work(a):
    import c11_beam_hidden_f as DF
    C_,K,v=a; return DF.decode(C_,K,v)['plain_idx']
if __name__=='__main__':
    plain,spaced=X.sources(None); rng=random.Random(41); jobs=[];meta=[]
    for name,v,mod,src,delete in (('C11 V-DELETE plants','V-DELETE-F',None,None,None),('C11 V-SILENT plants','V-SILENT-F',None,None,None),
                                  ('hybrid delete+soft+F','V-DELETE-F',29,plain,True),('hybrid silent+soft+F','V-SILENT-F',36,spaced,False)):
        if mod is None:
            base=v[:-2]; pl=X.make_plants(base,6,77,plain,spaced)
            for t,C_,K,WK in pl: jobs+= [(C_,K,v),(C_,WK,v)]; meta.append((name,t))
        else:
            for _ in range(6):
                ln=300; a=rng.randrange(len(src)-ln); P=src[a:a+ln]; K=[rng.randrange(mod) for _ in range(6*ln)]; W=[rng.randrange(mod) for _ in K]
                C_,t=enc_hybrid(P,K,rng,mod,delete); jobs+=[(C_,K,v),(C_,W,v)]; meta.append((name,t))
    with mp.Pool(2) as p: outs=p.map(work,jobs)
    import collections; R=collections.defaultdict(list)
    for i,(name,t) in enumerate(meta):
        ok,wr=outs[2*i],outs[2*i+1]
        R[name].append((X.lcs(ok,t)/max(len(ok),len(t),1), H.english_score(ok) if len(ok)>=8 else -99, H.english_score(wr) if len(wr)>=8 else -99))
    for name,rows in R.items():
        print(f"{name:24s} recovery {[round(r[0],3) for r in rows]}  min right-key score {min(r[1] for r in rows):.2f}  max wrong-key score {max(r[2] for r in rows):.2f}",flush=True)

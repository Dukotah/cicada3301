"""Fast screen for C11 constructions on real LP2: narrow beam over a short prefix, LM score per printed rune."""
import sys,os,math,time,random,pickle
sys.path.insert(0,'DATA/Dukotah_cicada3301/challenges'); sys.path.insert(0,'DATA/Dukotah_cicada3301/challenges/examples')
import numpy as np, c11_beam_hidden_f as D
D._LMS=D._train()
def make_decoder(beam,extra,topk):
    src=open(D.__file__).read()
    ns={'__file__':D.__file__}
    exec(compile(src.replace('return {"plain_idx": best[1]}','return {"plain_idx": best[1], "score": best[0]/max(1,len(C))}').replace("BEAM, EXTRA = 320, 3",f"BEAM, EXTRA = {beam}, {extra}").replace("        if not new:\n            break","        if not new:\n            return {'plain_idx': [], 'score': -99.0}").replace("TOPK_BY_DEPTH = (4, 3, 2)",f"TOPK_BY_DEPTH = {topk}"),'scr','exec'),ns)
    ns['_LMS']=D._LMS
    return ns['decode']
def lmscore(out,variant):
    LM=D._LMS['plain']; A=29
    if len(out)<5: return -99
    s=0
    for t in range(3,len(out)): s+=LM[(out[t-3]*A+out[t-2])*A+out[t-1],out[t]]
    return s/(len(out)-3)
if __name__=='__main__':
    import _heavy as H, c11_alt_constructions as X
    fast=make_decoder(12,2,(3,2))
    plain,spaced=X.sources(None); rng=random.Random(5)
    for v in ('V-DELETE','V-SILENT'):
        pl=X.make_plants(v,6,77,plain,spaced)
        t0=time.time(); good=[];bad=[]
        for t,C_,K,WK in pl:
            good.append(lmscore(fast(C_[:40],K,v)['plain_idx'],v)); bad.append(lmscore(fast(C_[:40],WK,v)['plain_idx'],v))
            for _ in range(5):
                W=[rng.randrange(36 if v=='V-SILENT' else 29) for _ in K]; bad.append(lmscore(fast(C_[:40],W,v)['plain_idx'],v))
        dt=(time.time()-t0)/(len(good)+len(bad))
        print(v,'correct',sorted(round(x,2) for x in good),'wrong max',round(max(bad),2),'wrong 99%',round(sorted(bad)[int(.99*len(bad))],2),'sec/decode',round(dt,3))

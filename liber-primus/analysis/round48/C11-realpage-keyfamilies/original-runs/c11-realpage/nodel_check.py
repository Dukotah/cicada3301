import sys,os,random,multiprocessing as mp
sys.path.insert(0,'C11TMP'); os.chdir('DATA/Dukotah_cicada3301'); sys.path.insert(0,'challenges')
import c11_alt_constructions as X, _heavy as H
def work(a):
    import screen as S
    d=S.make_decoder(320,3,(4,3,2)); C_,K=a; return d(C_,K,'V-DELETE')['plain_idx']
if __name__=='__main__':
    plain,_=X.sources(None); rng=random.Random(31); args=[];truth=[]
    for _ in range(8):
        a=rng.randrange(len(plain)-300); P=plain[a:a+240]; K=H.rand_key(rng,6*240)
        args.append((X._strict(P,K,29),K)); truth.append(P)
    with mp.Pool(2) as p: outs=p.map(work,args)
    recs=[X.lcs(o,t)/max(len(o),len(t)) for o,t in zip(outs,truth)]
    print('zero-deletion plants decoded as V-DELETE: recovery',[round(r,3) for r in recs],'mean %.3f'%(sum(recs)/len(recs)))

import sys,os,time,multiprocessing as mp
sys.path.insert(0,'C11TMP'); os.chdir('DATA/Dukotah_cicada3301'); sys.path.insert(0,'challenges')
import c11_alt_constructions as X, _heavy as H
CFG=eval(sys.argv[1]); N=int(sys.argv[2]); SEED=int(sys.argv[3])
def work(a):
    import screen as S
    dec=S.make_decoder(320,3,CFG); C_,K,v=a; t=time.time(); out=dec(C_,K,v)['plain_idx']; return out,time.time()-t
if __name__=='__main__':
    plain,spaced=X.sources(None); pl=X.make_plants('V-DELETE',N,SEED,plain,spaced)
    args=[(C_,K,'V-DELETE') for t,C_,K,WK in pl]+[(C_,WK,'V-DELETE') for t,C_,K,WK in pl]
    with mp.Pool(2) as p: res=p.map(work,args)
    outs=[r[0] for r in res]; secs=[r[1] for r in res[:N]]
    r=X.summarise(pl,outs[:N],outs[N:])
    recs=[X.lcs(o,t)/max(len(o),len(t),1) for (t,_,_,_),o in zip(pl,outs[:N])]
    print(CFG,'pass %d/%d'%(r['k'],r['n']),'mean rec %.3f min rec %.3f'%(sum(recs)/N,min(recs)),'med score %.3f wrong bar %.3f'%(r['median_score'],r['wrong_bar']),'sec/decode %.1f'%(sum(secs)/N),flush=True)

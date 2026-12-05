import sys,os,random,time
sys.path.insert(0,'C11TMP'); os.chdir('DATA/Dukotah_cicada3301')
import screen as S, c11_alt_constructions as X
fast=S.make_decoder(12,2,(3,2)); PRE=int(sys.argv[1])
plain,spaced=X.sources(None); rng=random.Random(9)
for v,M in (('V-DELETE',29),('V-SILENT',36)):
    pl=X.make_plants(v,10,123,plain,spaced); good=[];bad=[]; t0=time.time()
    for t,C_,K,WK in pl:
        good.append(fast(C_[:PRE],K,v)['score'])
        for _ in range(30): bad.append(fast(C_[:PRE],[rng.randrange(M) for _ in K],v)['score'])
    bad.sort(); import statistics as st
    mu,sd=st.mean(bad),st.pstdev(bad)
    print(v,'PRE',PRE,'correct min %.3f median %.3f | wrong mean %.3f sd %.3f max %.3f | correct-min z=%.1f'%(min(good),sorted(good)[5],mu,sd,bad[-1],(min(good)-mu)/sd),'%.3fs/decode'%((time.time()-t0)/(len(good)+len(bad))))

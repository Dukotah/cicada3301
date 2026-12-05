import sys,os,pickle,random,heapq,time
sys.path.insert(0,'C11TMP'); os.chdir('DATA/Dukotah_cicada3301')
import screen_f as S
import c11_alt_constructions as X, sympy, mpmath
part,nparts=int(sys.argv[1]),int(sys.argv[2])
fast=S.make_decoder(12,2,(3,2)); PRE=60
sys.path.insert(0,'LP'); import importlib.util
spec=importlib.util.spec_from_file_location('mylp','LP/lp.py'); L=importlib.util.module_from_spec(spec); spec.loader.exec_module(L)
P=L.load_pages(); allr=[]; off=[0]
for p in P: r=L.runes_only(p); allr+=r; off.append(off[-1]+len(r))
secs={'p15':off[15],'p18':off[18],'p23':off[23],'p30+9':off[30]+9,'p38':off[38],'p42':off[42],'p48+91':off[48]+91,'p55':off[55]}
rngS=random.Random(3302); sur=[]
for _ in range(len(allr)):
    x=rngS.randrange(29)
    while sur and x==sur[-1] and rngS.random()<0.813: x=rngS.randrange(29)
    sur.append(x)
C={k:sur[v:v+PRE] for k,v in secs.items()}
pr=list(sympy.primerange(2,20000)); mpmath.mp.dps=700
dig=lambda x:[int(d) for d in mpmath.nstr(x,650).replace('.','')[:600]]
fib=[0,1]
while len(fib)<600: fib.append(fib[-1]+fib[-2])
raw={'primes':pr[:600],'phi(p)':[p-1 for p in pr[:600]],'phi(n)':[int(sympy.totient(n)) for n in range(1,601)],'naturals':list(range(1,601)),
 'fib':fib,'pi':dig(mpmath.pi),'e':dig(mpmath.e),'sqrt2':dig(mpmath.sqrt(2)),'golden':dig(mpmath.phi),'prime_gaps':[b-a for a,b in zip(pr,pr[1:601])],
 'squares':[n*n for n in range(1,601)],'primes_gem':[L.PRIMES[p%29] for p in pr[:600]]}
panel=pickle.load(open('LP/panel256.pkl','rb'))
jobs=[]
for nm,s in raw.items():
    for o in range(61): jobs.append((nm,s,o,False))
for nm,s in (('panel',panel),('panel_rev',panel[::-1])):
    for o in range(256): jobs.append((nm,s,o,True))
for s,nm in pickle.load(open('LP/cicada_keys_raw_f.pkl','rb')).items(): jobs.append((nm,list(s),0,True))
# planted controls
E=X.sources(None)[0]; rng=random.Random(11)
def enc_hybrid(P,K,mod,delete,rng):
    out=[];j=0;cp=None
    for p in P:
        if p==0 and rng.random()<0.5: c=0
        else:
            c=(p+K[j])%mod; j+=1
            while c==cp and rng.random()<0.813: c=(p+K[j])%mod; j+=1
        cp=c
        if delete and rng.random()<0.187: continue
        if c<29: out.append(c)
    return out
kd=[x%29 for x in raw['phi(p)']]+[0]*2000
C['CTRL-DELETE']=enc_hybrid(E[5000:5300],kd,29,True,rng)[:PRE]
sp=X.sources(None)[1][9000:9400]; ks=[panel[(17+i)%256]%36 for i in range(2000)]
C['CTRL-SILENT']=enc_hybrid(sp,ks,36,False,rng)[:PRE]
def keyseq(s,o,wrap,M,n=6*PRE):
    out=[]
    for i in range(n):
        t=o+i
        if t>=len(s):
            if not wrap: break
            t%=len(s)
        out.append(s[t]%M)
    return out
tops={v:[] for v in ('V-DELETE-F','V-SILENT-F')}; t0=time.time(); cnt=0
for ji,(nm,s,o,wrap) in enumerate(jobs):
    if ji%nparts!=part: continue
    for v,M in (('V-DELETE-F',29),('V-SILENT-F',36)):
        k=keyseq(s,o,wrap,M)
        if len(k)<PRE+10: continue
        for neg in (0,1):
            kk=[(-x)%M for x in k] if neg else k
            for sec,c in C.items():
                if sec.startswith('CTRL') and sec!='CTRL-'+v[2:-2]: continue
                for atb in (0,1):
                    cc=[28-x for x in c] if atb else c
                    sc=float(fast(cc,kk,v)['score']); cnt+=1
                    item=(sc,nm[-50:],o,neg,atb,sec)
                    h=tops[v]
                    if len(h)<60: heapq.heappush(h,item)
                    elif item>h[0]: heapq.heapreplace(h,item)
    if ji%400==0: print(part,ji,len(jobs),cnt,round(time.time()-t0),flush=True)
pickle.dump(tops,open(f'C11TMP/hybnull_tops{part}.pkl','wb')); print('DONE',part,cnt,round(time.time()-t0),flush=True)

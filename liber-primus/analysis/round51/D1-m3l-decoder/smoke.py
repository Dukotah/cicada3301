import time, numpy as np, m3l as M
t=time.time()
LM=M.lm("en",True); LN=M.lm("en",False); LL=M.lm("latin",True)
print("lm", time.time()-t, LM.shape, np.exp(LM.reshape(-1,30)).sum(1)[:3], np.exp(LN.reshape(-1,30)).sum(1)[:3])
s=M.lp2(); hzb,hzc=M.hazard(s["lens"])
rng=np.random.default_rng(1)
ws=M.heldout_words("en","war")
for L in (60,120,240):
  for trial in range(3):
    w=M.plant_words(ws,L,rng); K=rng.integers(0,29,4*L)
    c,_=M.encrypt_m3l(w,K,-1)
    for mode,lmx in ((1,LM),(0,LN)):
      r=M.decode_m3l(c,K,0,-1,L,32,lmx,M.IDENT,hzb,hzc,0.0,mode,3,0,-1e18)
      Kr=rng.integers(0,29,4*L)
      r0=M.decode_m3l(c,Kr,0,-1,L,32,lmx,M.IDENT,hzb,hzc,0.0,mode,3,0,-1e18)
      print(L,mode,round(r[0]/L,3),round(r0[0]/L,3))
  p,b=M.decode_path(c,K,0,-1,L,32,LM,M.IDENT,hzb,hzc,0.0,1,3)
  print(M.show(p,b)); 
  tru=np.concatenate([np.array(x) for x in w])[:L]; print("acc",(p==tru).mean())
ct=s["ct"]; keys=rng.integers(0,29,(2000,1000)); out=np.zeros(2000); ab=np.zeros(2000,np.int64)
for W in (8,16,32):
  M.sweep_keys(ct[:240],keys,0,-1,240,W,LM,M.IDENT,hzb,hzc,0.0,1,3,0,-1e18,out,ab)
  t=time.time(); M.sweep_keys(ct[:240],keys,0,-1,240,W,LM,M.IDENT,hzb,hzc,0.0,1,3,0,-1e18,out,ab); print("W",W,"per decode ms",(time.time()-t)/2000*1e3, out.mean()/240, out.std()/240)

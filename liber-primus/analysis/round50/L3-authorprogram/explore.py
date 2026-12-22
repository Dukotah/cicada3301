"""EXPLORATORY (pre-PREREG): LP2 joint stats, English GP word-length distributions, LP1 cipher doublets."""
import json, numpy as np, l3lib as X
rng=np.random.default_rng(0)
s=X.lp2(); ct=s["ct"]
v=X.stat_vector(ct,s["wstart"],s["lens"],rng,mi=True); print("LP2",json.dumps(v))
print("lines",len(s["line_starts"]), "pages",len(s["page_starts"]))
h=np.bincount(s["lens"]); print("LP2 len hist", (h[:12]/h.sum()).round(4).tolist())
for name in ["moby","pride","war","kjv"]:
    for dg in (True,False):
        W=X.corpus_words(name,dg); L=np.array([len(r) for r,_ in W]); hh=np.bincount(L,minlength=12)[:12]/len(L)
        print(name,dg,"mean %.3f"%L.mean(),"punct/word %.3f"%np.mean([bool(p) for _,p in W]),(hh).round(4).tolist())
# LP1 solved ciphertext pages: doublets within words vs across '•'
import sys; sys.path.insert(0,X.LP+"/src")
from lp import corpus, gematria as gp
P=corpus.parse()
for p in P:
    r=p["runes"]
    if not r or "?" in p["key_note"] or not p["key_note"]: continue
    idx=[];ws=[];newword=True
    for ch in r:
        if ch in gp.RUNE_TO_IDX:
            idx.append(gp.RUNE_TO_IDX[ch]); ws.append(newword); newword=False
        elif ch in "•.:⁜\"-": newword=True
    idx=np.array(idx); ws=np.array(ws)
    if len(idx)<50: continue
    d=X.doublets(idx); acr=ws[d+1].sum()
    print("LP1",p["label"][:25],p["key_note"][:30],"n",len(idx),"D",len(d),"exp %.1f"%((len(idx)-1)/29),"across",acr,"words",ws.sum())

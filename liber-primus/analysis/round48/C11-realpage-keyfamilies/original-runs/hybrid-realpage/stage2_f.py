import sys,os,pickle
sys.path.insert(0,'C11TMP'); os.chdir('DATA/Dukotah_cicada3301')
src=open('C11TMP/search_f.py').read().split("tops={v:[]")[0].replace("part,nparts=int(sys.argv[1]),int(sys.argv[2])","part,nparts=0,1").replace("PRE=60","PRE=150")
exec(src)
import _heavy as H
full=S.make_decoder(320,3,(4,3,2))
tops={'V-DELETE-F':[],'V-SILENT-F':[]}
for f in ('C11TMP/hyb_tops0.pkl','C11TMP/hyb_tops1.pkl'):
    t=pickle.load(open(f,'rb'))
    for v in tops: tops[v]+=t[v]
srcs={nm[-50:]:(s,wrap) for nm,s,o,wrap in jobs}
for v,M in (('V-DELETE-F',29),('V-SILENT-F',36)):
    allc=sorted(tops[v],reverse=True); cand=[x for x in allc if x[5].startswith('CTRL')][:2]+[x for x in allc if not x[5].startswith('CTRL')][:14]
    print('\n==',v,'screen scores: best',round(cand[0][0],2),'25th',round(cand[-1][0],2))
    res=[]
    for sc,nm,o,neg,atb,sec in cand:
        s,wrap=srcs[nm]; k=keyseq(s,o,wrap,M,n=6*150)
        if neg: k=[(-x)%M for x in k]
        c=C[sec]; c=[28-x for x in c] if atb else c
        r=full(c,k,v); out=r['plain_idx']
        res.append((round(r['score'],3),round(H.english_score(out),3) if len(out)>=8 else -99,round(sc,2),sec,nm,o,neg,atb,''.join(L.LATIN[x] for x in out[:40])))
    for x in sorted(res,reverse=True): print(x)

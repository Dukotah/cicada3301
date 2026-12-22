import re, numpy as np, os, pickle
D=r'C:/Users/dukot/projects/cicada3301/liber-primus/data/'
MAP=[('TH',2),('EO',12),('NG',21),('OE',22),('AE',25),('IA',27),('IO',27),('EA',28),
     ('F',0),('U',1),('V',1),('O',3),('R',4),('C',5),('K',5),('Q',5),('G',6),('W',7),('H',8),('N',9),('I',10),
     ('J',11),('P',13),('X',14),('S',15),('Z',15),('T',16),('B',17),('E',18),('M',19),('L',20),('D',23),('A',24),('Y',26)]
def word2runes(w):
    out=[];i=0
    while i<len(w):
        for s,v in MAP:
            if w.startswith(s,i): out.append(v); i+=len(s); break
        else: i+=1
    return out
def corpus_words(maxchars=6_000_000):
    t=''
    for f in ('moby.txt','pride.txt','war.txt'):
        t+=open(D+f,encoding='utf8',errors='ignore').read()
    t=t[:maxchars].upper()
    return [word2runes(w) for w in re.findall(r"[A-Z]+",t)]
def model(cache='engmodel.pkl'):
    if os.path.exists(cache): return pickle.load(open(cache,'rb'))
    W=corpus_words(); s=np.array([r for w in W for r in w])
    uni=np.bincount(s,minlength=29)+1.0; uni=np.log(uni/uni.sum())
    tri=np.ones((29,29,29)); np.add.at(tri,(s[:-2],s[1:-1],s[2:]),1)
    tri=np.log(tri/tri.sum(axis=2,keepdims=True))
    bi=np.ones((29,29)); np.add.at(bi,(s[:-1],s[1:]),1); bi=np.log(bi/bi.sum(axis=1,keepdims=True))
    wl=np.bincount([len(w) for w in W if w],minlength=30)[:30]
    m=dict(uni=uni,bi=bi,tri=tri,wl=wl,sample=s[:400000])
    pickle.dump(m,open(cache,'wb')); return m
def tri_score(a,m):
    a=np.asarray(a)
    if len(a)<3: return -99
    return m['tri'][a[:-2],a[1:-1],a[2:]].mean()

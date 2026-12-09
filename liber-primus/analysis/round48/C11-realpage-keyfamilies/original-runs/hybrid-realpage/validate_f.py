import sys,os
os.chdir('DATA/Dukotah_cicada3301/liber-primus'); sys.path.insert(0,'DATA/Dukotah_cicada3301/challenges'); sys.path.insert(0,'DATA/Dukotah_cicada3301/challenges/examples')
import c11_beam_hidden_f as DF, skipdecode as sk
from lp import gematria as gp, corpus, ciphers, solve, score as _score
sys.path.insert(0,'tests'); import validate as V
from c11_alt_constructions import lcs
DF._LMS=DF._train(); scorer=_score.default()
for label,kind,key in (("73.jpg","tot",None),("03.jpg","vig","DIVINITY"),("14.jpg","vig","FIRFUMFERENFE")):
    page=corpus.page_by_label(label); idxs=gp.runes_to_indices(page["runes"]); n=len(idxs)
    st=lambda m:(V.phi_prime(m) if kind=="tot" else ciphers.repeat_key(gp.keyword_to_indices(key),m))
    ref=V.canon(solve.find_interrupters(page["runes"],st(n),sign=-1,beam_width=500,scorer=scorer)["plaintext"])
    K=[int(x)%29 for x in st(6*n)]
    for v in ("V-DELETE","V-DELETE-F"):
        out=V.canon(sk.idx_to_trans(DF.decode(idxs,K,v)["plain_idx"]))
        print(f"{label} {v:11s} recovery {lcs(out,ref)/max(len(out),len(ref)):.3f}  {out[:70]}",flush=True)

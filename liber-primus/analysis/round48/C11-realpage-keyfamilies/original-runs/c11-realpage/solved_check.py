"""2b: real solved Cicada ciphertext + its true key, decoded under the V-DELETE model."""
import sys,os
os.chdir('DATA/Dukotah_cicada3301/liber-primus'); sys.path.insert(0,'DATA/Dukotah_cicada3301/challenges'); sys.path.insert(0,'C11TMP')
import _heavy as H, screen as S, skipdecode as sk
from lp import gematria as gp, corpus, ciphers, solve, score as _score
sys.path.insert(0,'tests'); import validate as V
from c11_alt_constructions import lcs
full=S.make_decoder(320,3,(4,3,2)); scorer=_score.default()
for label,kind,key in (("03.jpg","vig","DIVINITY"),("14.jpg","vig","FIRFUMFERENFE"),("73.jpg","tot",None)):
    page=corpus.page_by_label(label); idxs=gp.runes_to_indices(page["runes"]); n=len(idxs)
    stream=V.phi_prime(n) if kind=="tot" else ciphers.repeat_key(gp.keyword_to_indices(key),n)
    ref=solve.find_interrupters(page["runes"],stream[:n] if False else (V.phi_prime(n) if kind=="tot" else ciphers.repeat_key(gp.keyword_to_indices(key),n)),sign=-1,beam_width=500,scorer=scorer)
    reft=V.canon(ref["plaintext"])
    stream=(V.phi_prime(6*n) if kind=="tot" else ciphers.repeat_key(gp.keyword_to_indices(key),6*n)); K=[int(x)%29 for x in stream]
    out=full(idxs,K,"V-DELETE")["plain_idx"]; mt=V.canon(sk.idx_to_trans(out))
    naive=V.canon(sk.idx_to_trans([(c-k)%29 for c,k in zip(idxs,K)]))
    dbl=sum(a==b for a,b in zip(idxs,idxs[1:]))
    print(f"{label} runes={n} F-interrupters={ref['n_interrupters']} cipher doublets={dbl}")
    print(f"   recovery vs reference: V-DELETE decoder {lcs(mt,reft)/max(len(mt),len(reft)):.3f} | naive no-skip {lcs(naive,reft)/max(len(naive),len(reft)):.3f}")
    print(f"   decoder output: {mt[:90]}")

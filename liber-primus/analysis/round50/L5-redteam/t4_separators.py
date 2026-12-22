"""T4: compare separator/gap classes between krisyotam, relikd, rtkd_master transcriptions on the unsolved stream."""
import os, sys, json, glob, collections
LP = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(LP, "src"))
from lp import gematria as gp
R = gp.RUNE_TO_IDX

def gaps(text, cls, ignore_nonrune_other=True):
    """return rune list, per-gap class string (gap after rune i), per-gap linebreak flag"""
    runes, gapc, lb = [], [], []
    cur = set(); curlb = False
    for ch in text:
        if ch in R:
            if runes:
                gapc.append("".join(sorted(cur))); lb.append(curlb)
            runes.append(R[ch]); cur = set(); curlb = False
        elif ch in cls:
            if cls[ch]: cur.add(cls[ch])
        elif ch in "\n/":
            curlb = True
    return runes, gapc, lb

KC = {"-": "w", ".": "c", "&": "P", "$": "S", "%": "", "§": "X"}
for d in "0123456789": KC[d] = "d"
kt = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
# unsolved = first 55 rune-bearing pages (as r49lib)
segs = [s for s in kt.split("%") if any(c in R for c in s)]
kt55 = "%".join(segs[:55])
kr, kg, kl = gaps(kt55, KC)

RC = {"•": "w", "⁘": "c", "⁜": "S", "⁚": "c2", " ": "", "\t": ""}
for d in "0123456789": RC[d] = "d"
files = ["p0-2", "p3-7", "p8-14", "p15-22", "p23-26", "p27-32", "p33-39", "p40-53", "p54-55"]
rt = "\n".join(open(os.path.join(LP, "data", "sources", "relikd_%s.txt" % f), encoding="utf-8").read() for f in files)
rr, rg, rl = gaps(rt, RC)

MC = dict(KC)
mt = open(os.path.join(LP, "data", "sources", "rtkd_master.txt"), encoding="utf-8").read()
mr, mg, ml = gaps(mt, MC)
# locate kr in mr
key = kr[:40]
start = next(i for i in range(len(mr) - 40) if mr[i:i + 40] == key)
mr, mg, ml = mr[start:start + len(kr)], mg[start:start + len(kr) - 1], ml[start:start + len(kr) - 1]

out = {"n_runes": len(kr), "relikd_runes": len(rr), "rtkd_runes_aligned": len(mr), "rtkd_start": start}
out["rune_eq_relikd"] = rr[:len(kr)] == kr
out["rune_eq_rtkd"] = mr == kr
def wb(c): return "w" in c or "c" in c or "c2" in c or "S" in c or "P" in c or "X" in c or "d" in c
def cmp(name, g2, l2):
    n = min(len(kg), len(g2))
    dis_wb = [i for i in range(n) if wb(kg[i]) != wb(g2[i])]
    dis_cls = [i for i in range(n) if (("c" in kg[i]) != ("c" in g2[i] or "c2" in g2[i]))]
    dis_lb = [i for i in range(n) if kl[i] != l2[i]]
    out[name] = dict(n_gaps=n, wordbreak_disagree=len(dis_wb), wordbreak_disagree_pos=dis_wb[:50],
                     clause_disagree=len(dis_cls), clause_pos=dis_cls[:50], linebreak_disagree=len(dis_lb),
                     linebreak_pos=dis_lb[:30],
                     k_wb=sum(map(wb, kg[:n])), o_wb=sum(map(wb, g2[:n])))
cmp("vs_relikd", rg, rl)
cmp("vs_rtkd", mg, ml)
# context for disagreements
inv = gp.IDX_TO_RUNE
def ctx(i, g):
    return "".join(inv[kr[j]] + ("|" if wb(g[j]) else "") for j in range(max(0, i - 6), min(len(kr) - 1, i + 6)))
out["examples_relikd"] = [(i, ctx(i, kg), ctx(i, rg)) for i in out["vs_relikd"]["wordbreak_disagree_pos"][:20]]
out["examples_rtkd"] = [(i, ctx(i, kg), ctx(i, mg)) for i in out["vs_rtkd"]["wordbreak_disagree_pos"][:20]]
json.dump(out, open("t4_separators.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if not k.startswith("examples")}, ensure_ascii=False)[:3000])
for e in out["examples_relikd"][:20]: print("R", e)
for e in out["examples_rtkd"][:20]: print("M", e)

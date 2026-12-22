"""T6 (coordinator extra): red-team L3's 'LP2 printed word lengths are Latin-letter counts, not GP rune counts'.
Checks: (a) LP2 segmentation variants; (b) digraph handling (full Cicada set vs TH/NG/ING only vs LP1's empirical usage);
(c) LP1's own printed lengths (= rune counts of real Cicada English); (d) other registers (archaic/occult English, Latin, German)."""
import json, os, re, sys, glob
import numpy as np
import l5lib as LL
sys.path.insert(0, os.path.join(LL.LP, "analysis", "round50", "L3-authorprogram"))
import l3lib as X
LP = LL.LP; R = LL.R
K = 12
def hist(a):
    a = np.asarray(a); a = a[a > 0]
    return np.bincount(np.minimum(a, K), minlength=K + 1)[1:].astype(float)
def G(obs, p):
    p = (p + 1e-9) / (p + 1e-9).sum(); n = obs.sum(); m = obs > 0
    return float(2 * (obs[m] * np.log(obs[m] / (n * p[m]))).sum())
def summ(h): return dict(n=int(h.sum()), f1=h[0] / h.sum(), f2=h[1] / h.sum(), f3=h[2] / h.sum(), mean=float((np.arange(1, K + 1) * h).sum() / h.sum()))

# ---- LP2 segmentation variants
txt = open(os.path.join(LP, "data", "krisyotam_runes.txt"), encoding="utf-8").read()
pages = [s for s in txt.split("%") if any(c in R for c in s)]
def seglens(pg_list, brk, page_brk, line_brk):
    lens, cur = [], 0
    for s in pg_list:
        for ch in s:
            if ch in R: cur += 1
            elif ch in brk or (line_brk and ch in "/\n") or ch.isdigit() or ch == "§":
                if cur: lens.append(cur)
                cur = 0
        if page_brk and cur: lens.append(cur); cur = 0
    if cur: lens.append(cur)
    return np.array(lens)
LP2 = {
    "r49 (as L3)": X.lp2()["lens"],
    "page break = break": seglens(pages[:55], "-.$&", True, False),
    "line break = break": seglens(pages[:55], "-.$&", True, True),
    "clause '.' not a break": seglens(pages[:55], "-$&", False, False),
}
# 'hyphenation': drop the last word of each line that has no line-end separator and the first word of the next line
# (i.e. remove every word that spans a printed line break)
d = LL.load(); w = d["word"]; ln = d["line"]
span = set(w[1:][(ln[1:] != ln[:-1]) & (w[1:] == w[:-1])])
_, inv, cnt = np.unique(w, return_inverse=True, return_counts=True)
uw = np.unique(w)
LP2["drop words spanning a line break"] = np.array([c for u, c in zip(uw, cnt) if u not in span])
# ---- LP1 printed lengths (cipher side, rtkd master, LP1 = runes before LP2 start)
mt = open(os.path.join(LP, "data", "sources", "rtkd_master.txt"), encoding="utf-8").read()
key = "".join(ch for ch in pages[0] if ch in R)[:40]
mr = "".join(ch for ch in mt if ch in R); st = mr.find(key)
# walk master text up to the st-th rune
cnt_r = 0; cut = 0
for i, ch in enumerate(mt):
    if ch in R:
        if cnt_r == st: cut = i; break
        cnt_r += 1
lp1_txt = mt[:cut]
LP1 = seglens(lp1_txt.split("%"), "-.$&", False, False)
# ---- corpora
def words_of(path):
    raw = open(path, encoding="utf-8", errors="ignore").read()
    a = raw.find("*** START"); b = raw.find("*** END")
    if a >= 0: raw = raw[raw.find("\n", a):b if b > 0 else None]
    return [t.replace("'", "") for t in X.text_tokens(raw) if t not in ".,;:!?"][:300000]
DIG_TH = {"ING": 21, "TH": 2, "NG": 21}
def runes_min(wd):
    out = 0; i = 0
    while i < len(wd):
        for L_ in (3, 2):
            if wd[i:i + L_] in DIG_TH: i += L_; out += 1; break
        else:
            out += 1 + (1 if wd[i] == "Q" else 0) - (1 if (wd[i] == "U" and i > 0 and wd[i - 1] == "Q") else 0); i += 1
    return out
corp = {
    "moby": "data/moby.txt", "pride": "data/pride.txt", "war": "data/war.txt", "kjv": "data/kjv.txt",
    "self_reliance": "data/keys/self_reliance.txt", "mabinogion": "data/keys/mabinogion.txt",
    "king_in_yellow": "data/keys/king_in_yellow.txt", "book_of_the_law": "data/keys/book_of_the_law.txt",
    "agrippa_1651_b1": "data/keys/armada18/agrippa_occult_philosophy_book1_1651jf.txt",
    "blavatsky": "data/keys/armada18/blavatsky_secret_doctrine_v1.txt",
    "cicada_koans_lp": "data/keys/armada18/cicada_koans_and_lp_sections.txt",
    "cicada_2012_13_texts": "data/keys/armada18/cicada_2012_2013_puzzle_texts.txt",
    "latin_28233": "analysis/latin/latin_28233.txt", "latin_218": "analysis/latin/latin_218.txt",
    "german_faust": "analysis/round10b/B6-non-english-plaintext/corpora/de_faust.txt",
}
lp2h = hist(LP2["r49 (as L3)"])
out = {"LP2_variants": {}, "registers": {}}
for k, v in LP2.items():
    out["LP2_variants"][k] = summ(hist(v))
out["LP1_printed_runecounts"] = summ(hist(LP1))
out["G_LP2_vs_LP1printed"] = G(lp2h, hist(LP1) + 0.5)
for nm, p in corp.items():
    fp = os.path.join(LP, p)
    if not os.path.exists(fp): out["registers"][nm] = "missing"; continue
    ws = words_of(fp)
    if len(ws) < 3000: out["registers"][nm] = "too short (%d words)" % len(ws); continue
    lt = hist([len(x) for x in ws]); rf = hist([len(X.word_to_runes(x, True)) for x in ws]); rm = hist([runes_min(x) for x in ws])
    row = dict(words=len(ws))
    for lab, h in (("letters", lt), ("runes_full_digraphs", rf), ("runes_TH_NG_only", rm)):
        row[lab] = dict(G_vs_LP2=G(lp2h, h), **summ(h))
    out["registers"][nm] = row
    print(nm, {k: (round(v["G_vs_LP2"], 1), round(v["f2"], 3), round(v["mean"], 2)) for k, v in row.items() if isinstance(v, dict)}, flush=True)
# also: all LP2 variants vs pooled-English letters / runes (pool L3's four held-out texts)
pool = [x for nm in ("self_reliance", "mabinogion", "king_in_yellow", "book_of_the_law") for x in words_of(os.path.join(LP, corp[nm]))]
pl = hist([len(x) for x in pool]); pr = hist([len(X.word_to_runes(x, True)) for x in pool]); pm = hist([runes_min(x) for x in pool])
for k, v in LP2.items():
    h = hist(v)
    out["LP2_variants"][k].update(G_letters=G(h, pl), G_runes_full=G(h, pr), G_runes_THNG=G(h, pm))
out["LP1printed_vs_pool"] = dict(G_letters=G(hist(LP1), pl), G_runes_full=G(hist(LP1), pr), G_runes_THNG=G(hist(LP1), pm))
print(json.dumps(out["LP2_variants"], indent=0, default=float))
print("LP1", out["LP1_printed_runecounts"], out["LP1printed_vs_pool"], "G LP2|LP1", out["G_LP2_vs_LP1printed"])
json.dump(out, open("t6_lettercount.json", "w"), indent=1, default=float)

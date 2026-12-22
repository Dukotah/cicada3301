"""T1: try to break 'LP2 printed word lengths are (English) Latin-letter counts'.

G-test of LP2's 2,896 printed lengths (classes 1..12+) against a model length distribution, exactly as
R50-L5 t6 (G_vs_LP2: LP2 counts vs a corpus distribution). Lower G = better fit; df = 11; a perfect zero-param
model has E[G] ~ 11 (+ corpus sampling noise).

(a) non-English languages counted in native letters, folded Latin letters, GP runes (full digraphs) and runes
    without digraphs;
(b) English under alternative conventions (digraph runes, TH/NG only, Y-for-TH 'ye/yt', vowel-dropping shorthand,
    hyphenated compounds kept whole, apostrophe as a character, function-word dropping, word merging q);
(c) smooth decoy tables (shifted Poisson, geometric, negative binomial, discretised log-normal, dictionary types);
(d) the long-word tail: which English register (library of ~150 texts) fits best, and its residuals.
"""
import glob, json, os, re, html
import numpy as np
from scipy import stats, optimize
import corpus_lib as C

rng = np.random.default_rng(51)
L = C.lp2_lens(); OBS = C.hist(L); n = OBS.sum()
out = dict(LP2=C.summ(OBS))
LP = C.LP; S = C.SCRATCH


def rd(p):
    return open(p, encoding="utf-8", errors="ignore").read()


def strip_tags(t):
    t = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", t)
    return html.unescape(re.sub(r"<[^>]+>", " ", t))


# ------------------------------------------------------------------ (a) foreign registers
def foreign():
    R = {}
    R["dutch_havelaar"] = C.strip_gutenberg(rd(S + "/nl_havelaar.txt"))
    R["esperanto_krestomatio"] = C.strip_gutenberg(rd(S + "/g8224.txt"))
    R["esperanto_koro_tero"] = C.strip_gutenberg(rd(S + "/g20802.txt"))
    R["french_miserables"] = C.strip_gutenberg(rd(S + "/g17489.txt"))
    R["italian_commedia"] = C.strip_gutenberg(rd(S + "/g1012.txt"))
    R["spanish_quijote"] = C.strip_gutenberg(rd(S + "/g2000.txt"))
    R["finnish_kalevala"] = C.strip_gutenberg(rd(S + "/g7000.txt"))
    R["german_faust_g2229"] = C.strip_gutenberg(rd(S + "/g2229.txt"))
    R["german_de2"] = C.strip_gutenberg(rd(LP + "/analysis/round10b/B6-non-english-plaintext/corpora/de_2.txt"))
    for f in ("latin_28233", "latin_218", "latin_12472"):
        R[f] = C.strip_gutenberg(rd(LP + "/analysis/latin/%s.txt" % f))
    R["welsh_mabinogion"] = rd(LP + "/data/keys/welsh/welsh_mabinogion.txt")
    R["old_english_beowulf"] = C.strip_gutenberg(rd(LP + "/analysis/round10b/B6-non-english-plaintext/corpora/oe_beowulf.txt"))
    R["old_norse_sagas"] = " ".join(strip_tags(rd(S + "/on_%s.html" % k)) for k in ("egils", "ynglinga", "volsunga"))
    R["greek_nt_nestle"] = " ".join(" ".join(re.findall(r"[\u0370-\u03ff\u1f00-\u1fff]+", strip_tags(rd(S + "/gr_%s.xhtml" % b))))
                                     for b in ("Matthew", "Mark", "Luke", "John", "Acts"))
    heb = ""
    for b in ("Gen", "Exod"):
        ws = re.findall(r"<w[^>]*>([^<]*)</w>", rd(S + "/he_%s.xml" % b))
        heb += " ".join(w.replace("/", "") for w in ws) + " "
    R["hebrew_wlc_consonants"] = heb
    return R


def hebrew_cons(w):
    return sum(1 for c in w if "\u05d0" <= c <= "\u05ea")


res_a = {}
for name, raw in foreign().items():
    ws = C.words_native(raw)
    if name.startswith("hebrew"):
        ws = [w for w in re.findall(r"[\u0590-\u05ff]+", raw)]
        conv = {"letters_native": [hebrew_cons(w) for w in ws]}
    else:
        conv = {"letters_native": [C.letters(w) for w in ws],
                "letters_folded": [C.fold_letters(w) for w in ws],
                "runes_digraph": [C.runes(w, True) for w in ws],
                "runes_nodigraph": [C.runes(w, False) for w in ws]}
    row = dict(words=len(ws))
    for k, v in conv.items():
        h = C.hist(v); row[k] = dict(G=C.G(OBS, h), **C.summ(h))
    res_a[name] = row
    print(name, len(ws), {k: (round(row[k]["G"], 1), round(row[k]["f2"], 3), round(row[k]["mean"], 2)) for k in conv}, flush=True)
out["a_foreign"] = res_a

# ------------------------------------------------------------------ (b) English conventions
ENG = {"moby": "data/moby.txt", "war": "data/war.txt", "pride": "data/pride.txt",
       "king_in_yellow": "data/keys/king_in_yellow.txt", "mabinogion_en": "data/keys/mabinogion.txt",
       "self_reliance": "data/keys/self_reliance.txt", "book_of_the_law": "data/keys/book_of_the_law.txt",
       "agrippa_b1": "data/keys/armada18/agrippa_occult_philosophy_book1_1651jf.txt"}
VOW = set("AEIOU")
FUNC = {"THE", "A", "AN"}


def eng_tokens(raw, keep_hyphen=False, keep_apos=False):
    raw = C.strip_gutenberg(raw).upper().replace("\u2019", "'")
    pat = r"[A-Z]+(?:['-][A-Z]+)*" if keep_hyphen else r"[A-Z]+(?:'[A-Z]+)?"
    toks = re.findall(pat, raw)
    if not keep_apos:
        toks = [t.replace("'", "") for t in toks]
    return toks[:300000]


def vowel_drop(w):
    return w[0] + "".join(c for c in w[1:] if c not in VOW) if w else w


def ye(w):
    return {"THE": "YE", "THAT": "YT", "THEE": "YE", "THOU": "YU"}.get(w, w)


def merged(lens, q, rng):
    """Drop each space independently w.p. q (merge adjacent words)."""
    lens = np.asarray(lens)
    cut = rng.random(len(lens) - 1) >= q
    grp = np.concatenate([[0], np.cumsum(cut)])
    return np.bincount(grp, weights=lens).astype(int)


res_b = {}
pooled = {}
for nm, p in ENG.items():
    raw = rd(os.path.join(LP, p))
    t = eng_tokens(raw)
    th = eng_tokens(raw, keep_hyphen=True)
    ta = eng_tokens(raw, keep_apos=True)
    conv = {
        "letters": [len(w) for w in t],
        "runes_digraph": [len(C.X.word_to_runes(w, True)) for w in t],
        "letters_Y_for_TH": [len(ye(w)) for w in t],
        "letters_vowel_drop": [len(vowel_drop(w)) for w in t],
        "letters_hyphen_whole": [len(w.replace("-", "")) for w in th],
        "letters_hyphen_counted": [len(w) for w in th],
        "letters_apostrophe_counted": [len(w) for w in ta],
        "letters_drop_THE_A_AN": [len(w) for w in t if w not in FUNC],
        "letters_drop_short_le2": [len(w) for w in t if len(w) > 2],
    }
    row = {}
    for k, v in conv.items():
        h = C.hist(v); row[k] = dict(G=round(C.G(OBS, h), 2), f2=round(float(C.summ(h)["f2"]), 4), mean=round(C.summ(h)["mean"], 3))
        pooled.setdefault(k, []).extend(v)
    # 1-parameter merge fit on letters
    lens = np.array(conv["letters"]); best = None
    for q in np.arange(0, 0.205, 0.01):
        g = C.G(OBS, C.hist(merged(lens, q, rng)))
        if best is None or g < best[1]:
            best = (round(float(q), 2), round(g, 2))
    row["letters_merge_bestq"] = dict(q=best[0], G=best[1])
    res_b[nm] = row
    print(nm, {k: v["G"] for k, v in row.items() if "G" in v}, flush=True)
res_b["POOLED"] = {k: dict(G=round(C.G(OBS, C.hist(v)), 2), **{kk: round(float(vv), 4) for kk, vv in C.summ(C.hist(v)).items()})
                   for k, v in pooled.items()}
out["b_english_conventions"] = res_b
print("pooled", {k: v["G"] for k, v in res_b["POOLED"].items()})

# ------------------------------------------------------------------ (c) smooth decoy tables
ks = np.arange(1, 400)


def to12(p):
    p = p / p.sum(); h = np.zeros(C.K); h[:11] = p[:11]; h[11] = p[11:].sum(); return h


fams = {
    "shifted_poisson(1p)": (lambda th: to12(stats.poisson.pmf(ks - 1, th[0])), [3.5]),
    "geometric(1p)": (lambda th: to12(stats.geom.pmf(ks, 1 / th[0])), [4.5]),
    "negbin_shifted(2p)": (lambda th: to12(stats.nbinom.pmf(ks - 1, th[0], th[1] / (th[1] + 1))), [5., 1.5]),
    "lognormal_disc(2p)": (lambda th: to12(stats.lognorm.cdf(ks + .5, th[1], scale=th[0]) - stats.lognorm.cdf(ks - .5, th[1], scale=th[0])), [4., .5]),
    "binomial_shifted(2p)": (lambda th: to12(stats.binom.pmf(ks - 1, int(round(th[0])), th[1])), [15, .25]),
    "gamma_disc(2p)": (lambda th: to12(stats.gamma.cdf(ks + .5, th[0], scale=th[1]) - stats.gamma.cdf(ks - .5, th[0], scale=th[1])), [3., 1.5]),
}
res_c = {}
for nm, (f, x0) in fams.items():
    def obj(th):
        try:
            p = f(th)
            if not np.all(np.isfinite(p)) or p.sum() <= 0:
                return 1e9
            return C.G(OBS, p)
        except Exception:
            return 1e9
    r = optimize.minimize(obj, x0, method="Nelder-Mead", options=dict(maxiter=4000, xatol=1e-4, fatol=1e-4))
    p = f(r.x)
    res_c[nm] = dict(G=round(float(r.fun), 2), params=[float(x) for x in r.x],
                     resid=((OBS - n * p) / np.sqrt(n * p)).round(2).tolist())
    print(nm, res_c[nm]["G"], r.x, flush=True)
# dictionary types (each distinct word once) from pooled English, and token/type mixtures (1p)
allt = []
for nm in ("moby", "war", "pride"):
    allt += eng_tokens(rd(os.path.join(LP, ENG[nm])))
types = sorted(set(allt)); ht = C.hist([len(w) for w in types]); htok = C.hist([len(w) for w in allt])
res_c["dictionary_types"] = dict(G=round(C.G(OBS, ht), 2), **{k: round(float(v), 4) for k, v in C.summ(ht).items()})
bm = min(((C.G(OBS, (1 - a) * htok / htok.sum() + a * ht / ht.sum()), a) for a in np.arange(0, 1.001, 0.01)))
res_c["token_type_mixture(1p)"] = dict(G=round(bm[0], 2), alpha=round(float(bm[1]), 2))
out["c_decoy_tables"] = res_c

# ------------------------------------------------------------------ (d) long-word tail across the library
fs = sorted(set(glob.glob(LP + "/data/keys/armada18/*.txt") + glob.glob(LP + "/data/keys/armada19/*.txt")
                + glob.glob(LP + "/data/keys/campaign13/*.txt") + glob.glob(LP + "/analysis/skeleton/corpus/*.txt")
                + glob.glob(LP + "/data/*.txt") + glob.glob(LP + "/data/keys/*.txt")))
fs = [f for f in fs if "quadgram" not in f and "runes" not in f and "words_expanded" not in f and "lp1_runes" not in f]
res_d = []
for f in fs:
    t = eng_tokens(rd(f))
    if len(t) < 5000:
        continue
    h = C.hist([len(w) for w in t]); p = h / h.sum()
    hr = C.hist([len(C.X.word_to_runes(w, True)) for w in t])
    lens = np.array([len(w) for w in t]); bq = min((C.G(OBS, C.hist(merged(lens, q, rng))), q) for q in np.arange(0, .155, .01))
    res_d.append(dict(text=os.path.relpath(f, LP).replace("\\", "/"), words=len(t), G_letters=round(C.G(OBS, h), 2),
                      G_runes=round(C.G(OBS, hr), 2), f2=round(float(p[1]), 4), mean=round(C.summ(h)["mean"], 3),
                      f7p=round(float(p[6:].sum()), 4), G_merge_best=round(bq[0], 2), q_best=round(float(bq[1]), 2),
                      resid=((OBS - n * p) / np.sqrt(n * p + 1e-12)).round(2).tolist()))
res_d.sort(key=lambda r: r["G_letters"])
out["d_library"] = dict(n_texts=len(res_d), top15=res_d[:15],
                        runes_best=min(r["G_runes"] for r in res_d),
                        n_runes_beat_median_letters=int(sum(r["G_runes"] < np.median([x["G_letters"] for x in res_d]) for r in res_d)),
                        n_runes_lt_letters=int(sum(r["G_runes"] < r["G_letters"] for r in res_d)),
                        median_G_letters=float(np.median([r["G_letters"] for r in res_d])),
                        all=[{k: r[k] for k in ("text", "words", "G_letters", "G_runes", "f2", "mean", "f7p", "G_merge_best", "q_best")} for r in res_d])
for r in res_d[:15]:
    print(r["text"], r["G_letters"], r["G_runes"], r["mean"], r["f7p"], r["G_merge_best"], r["q_best"])
json.dump(out, open(os.path.join(C.HERE, "t1_registers.json"), "w"), indent=1, default=float)

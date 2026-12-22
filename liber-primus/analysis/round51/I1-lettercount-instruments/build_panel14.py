"""R51 I1: build the letter-wise registers EN_LETTER and LA_LETTER in panel-R36's own format and append them to
panel-R36 -> models/panel-r51-14.npz (14 registers).  The 12 panel-R36 LMs, LP1_LOO and their 12x12 null block are
copied VERBATIM; the two new LMs use build_models_r36.build_lm (Jelinek-Mercer trigram, lambdas 0.70/0.20/0.09/0.01,
first half TRAINS by words, second half held out); null = build_models_r36.calibrate (20,000 uniform rune strings x 14
lengths, seed 3301) on all 14 columns, then the 12x12 block of mu/sd/corr is overwritten with panel-R36's stored values
(asserting agreement).  Also writes models/testhalves-r51-letter.npz (held-out letter-wise runes + word lengths for
EN_LETTER, KJV_LETTER (plant-only, not a register), LA_LETTER).   python -X utf8 build_panel14.py"""
import os, sys, json, time
from lw import *

t0 = time.time()
assert sha(P36) == P36_SHA
sys.argv = [sys.argv[0], "--nine=rebuild"]
BM = load_mod("build_models_r36", os.path.join(AN, "round36", "I1-new-registers", "build_models_r36.py"))
os.makedirs(MODELS, exist_ok=True)
z = np.load(P36, allow_pickle=False)
regs12 = [str(s) for s in z["registers"]]
C = corpora_lw()
lms, test, info = {}, {}, {}
for r, ((ru, ln), src) in C.items():
    tr, te, tl = split_words(ru, ln)
    test[r] = (te, tl)
    info[r] = {"sources": [{"path": os.path.relpath(p, LP).replace("\\", "/"), "sha256": sha(p)} for p in src],
               "runes_total": int(len(ru)), "words_total": int(len(ln)), "train_runes": int(len(tr)), "test_runes": int(len(te)),
               "mean_word_len_letters": round(float(ln.mean()), 4),
               "rune_hist_top": np.bincount(ru, minlength=29).tolist()}
    if r in NEW_REGS:
        lms[r] = BM.build_lm(tr)
REGS = regs12 + NEW_REGS
LM = np.concatenate([z["LM"].astype(np.float64), np.stack([lms[r] for r in NEW_REGS])], axis=0)
LMF = LM.astype(np.float32).astype(np.float64).reshape(len(REGS), -1)
grid = [int(x) for x in z["len_grid"]]
mu, sd, corr, qs = BM.calibrate(LMF, grid, BM.NULL_DRAWS, seed=BM.NULL_SEED)
dmu = float(np.abs(mu[:, :12] - z["mu"]).max()); dsd = float(np.abs(sd[:, :12] / z["sd"] - 1).max())
print("12-block agreement: max|dmu|", dmu, "max rel dsd", dsd)
assert dmu < 1e-3 and dsd < 1e-2
mu[:, :12] = z["mu"]; sd[:, :12] = z["sd"]; corr[:, :12, :12] = z["corr"]
np.savez_compressed(P14, registers=np.array(REGS), LM=LM.astype(np.float32), LP1_LOO=z["LP1_LOO"],
                    len_grid=z["len_grid"], mu=mu, sd=sd, corr=corr, lambdas=z["lambdas"], lp1_mix=z["lp1_mix"],
                    null_draws=z["null_draws"], null_seed=z["null_seed"])
np.savez_compressed(T14, **{r: test[r][0].astype(np.int16) for r in test}, **{r + "_lens": test[r][1].astype(np.int16) for r in test})
i240 = grid.index(240)
out = {"lane": "round51/I1-lettercount-instruments", "built": time.strftime("%Y-%m-%dT%H:%M:%S"),
       "base_panel": {"path": "data/panels/panel-r36.npz", "sha256": P36_SHA},
       "registers": REGS, "new_registers": NEW_REGS, "corpora": info,
       "twelve_block_agreement": {"max_abs_dmu": dmu, "max_rel_dsd": dsd},
       "null_new": {r: {"mu": mu[:, REGS.index(r)].round(5).tolist(), "sd": sd[:, REGS.index(r)].round(5).tolist()} for r in NEW_REGS},
       "corr_L240_new_vs_all": {r: dict(zip(REGS, corr[i240, REGS.index(r)].round(4).tolist())) for r in NEW_REGS},
       "z_quantiles_L120_L240": {k: qs[k] for k in ("128", "240") if k in qs},
       "panel14_sha256": sha(P14), "testhalves_sha256": sha(T14), "elapsed_s": round(time.time() - t0, 1)}
json.dump(out, open(os.path.join(HERE, "out_build14.json"), "w"), indent=1)
print(json.dumps({k: out[k] for k in ("panel14_sha256", "elapsed_s")}))

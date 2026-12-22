import json, os, numpy as np
R=json.load(open('test3_real.json')); C=json.load(open('test3_control.json'))
nullf='test3_null.json'; N=json.load(open(nullf)) if os.path.exists(nullf) else None
real_best=max(r['top'][0][0] for r in R)
out=dict(lane='R50-L2-coldread',
 descriptive=dict(n_runes=12956,pages=55,ioc_x29=0.99987,unigram_chi2=26.36,lag1_equal=86,lag1_expected=446.7,
   lag1_rate_within_word=0.00622,lag1_rate_across_word=0.00784,lag1_nonzero_diff_chi2=41.38,lag1_nonzero_df=27,
   other_lags_1_6000_max_chi2_diff_or_sum='none >75 except lag1 (344)',period_ioc_1_599_max=[539,1.044],
   page_doublet_dispersion_chi2=[58.8,54],doublet_gap_mean_sd=[150.8,142.4],
   word_len_frac_1to5=[0.096,0.187,0.238,0.168,0.106],english_running_key_pred_ioc_x29=1.0487,digit_key_pred_ioc_x29=1.0346),
 test1_depth=json.load(open('test1_depth.json')),
 test2_doublet_models=json.load(open('test2_doublet.json')),
 test3=dict(controls=C, real_best=real_best,
   real_top=[dict(seg=r['seg'],top=r['top'][0]) for r in sorted(R,key=lambda r:-r['top'][0][0])[:10]],
   real_median_best=float(np.median([r['top'][0][0] for r in R])),
   null_max=(max(r['top'][0][0] for r in N) if N else None),
   null_median_best=(float(np.median([r['top'][0][0] for r in N])) if N else None),
   bar='crosser iff real_best >= max(null_max+0.15, -3.60)',
   coverage='26 sequences x 3 ops x {rune, diff, rune+F-interrupter DP} x offsets 0..2999 (global: 0..1999, first 1000 runes) x resets {global, 8 sections, 55 pages}; segment scored on first 100 (page) / 150 (section) runes',
   power='7/7 planted controls recovered to exact plaintext (trigram -2.21); real An End page decodes at -2.64 via prime_minus1 F-interrupter DP'))
out['test3']['crosser']= bool(N is not None and real_best>=max(out['test3']['null_max']+0.15,-3.60)) or (real_best>=-3.60 and N is None)
json.dump(out,open('results.json','w'),indent=1,default=float); print(out['test3']['real_best'],out['test3']['null_max'],out['test3']['null_median_best'],out['test3']['crosser'])

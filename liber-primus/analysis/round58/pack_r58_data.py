"""Export compact binary data packs for Round 58 Zero-MSVC NVRTC CUDA runner."""
from __future__ import annotations

import hashlib
import json
import os
import random
import shutil
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
LP = HERE.parent.parent
ROOT = LP.parent
for p in (str(HERE), str(ROOT / "challenges"), str(ROOT / "challenges" / "examples"),
          str(LP / "src"), str(LP / "analysis" / "round49"), str(LP / "analysis" / "campaign18_skip")):
    if p not in sys.path:
        sys.path.insert(0, p)

import _heavy as H  # noqa: E402
import c9_rejection_loops as C9  # noqa: E402
import c17_retsam3301.v_interval as VI  # noqa: E402
import c17_retsam3301.v_prefix as VPF  # noqa: E402
import c17_retsam3301.v_product as VP  # noqa: E402
import c34_unified_decoder as U  # noqa: E402
import r58_data as D  # noqa: E402

OUT = Path("/root/cicada_r58_data/gpu_pack")
OUT.mkdir(parents=True, exist_ok=True)
KEY_NEED = 420
GPU_CONS = ("V-PREFIX", "V-PRODUCT", "V-INTERVAL", "V-NULL", "V-BACK")


def calibrate_l240_14(lm_all: np.ndarray, mu12: np.ndarray, sd12: np.ndarray, n_draws: int = 8000):
    """Calibrate exact L=240 mu/sd on EN_LETTER and LA_LETTER (regs 12, 13) matching build_models_r36."""
    rng = np.random.default_rng(3301)
    # Use vectorized sampling for regs 12, 13 (and verify 0 against panel-r36!)
    means = np.empty((n_draws, 3), dtype=np.float64)
    lm0 = lm_all[0]
    lm12 = lm_all[12]
    lm13 = lm_all[13]
    for b0 in range(0, n_draws, 500):
        bs = min(500, n_draws - b0)
        x = rng.integers(0, 29, size=(bs, 240), dtype=np.int32)
        a, b, c = x[:, :-2], x[:, 1:-1], x[:, 2:]
        means[b0:b0 + bs, 0] = lm0[a, b, c].mean(axis=1)
        means[b0:b0 + bs, 1] = lm12[a, b, c].mean(axis=1)
        means[b0:b0 + bs, 2] = lm13[a, b, c].mean(axis=1)
    dmu0 = abs(means[:, 0].mean() - mu12[0])
    dsd0 = abs(means[:, 0].std() / sd12[0] - 1.0)
    print(f"Calib check reg0 EN_MODERN: |dmu|={dmu0:.6f} rel_dsd={dsd0:.5f} (n={n_draws})")
    mu14 = np.zeros(14, dtype=np.float64)
    sd14 = np.zeros(14, dtype=np.float64)
    mu14[:12] = mu12
    sd14[:12] = sd12
    mu14[12] = float(means[:, 1].mean())
    sd14[12] = float(means[:, 1].std())
    mu14[13] = float(means[:, 2].mean())
    sd14[13] = float(means[:, 2].std())
    return mu14, sd14


def main():
    t0 = time.time()
    lm_all, regs, mu_fb, sd_fb, lm_src = U.load_panel14()
    mu14, sd14 = calibrate_l240_14(lm_all, mu_fb[:12], sd_fb[:12], n_draws=10000)

    # Copy exact g2_lmt14.f32
    lmt_dst = OUT / "g2_lmt14.f32"
    shutil.copy2(lm_src, lmt_dst)

    # LP2 canon & starts
    ct, sts, sect_sts = D.lp2_starts()
    (OUT / "lp2_ct.u8").write_bytes(ct.astype(np.uint8).tobytes())

    # F1 pack
    nums = D.numeric_streams()
    stream_names = sorted(nums.keys())
    streams = np.stack([nums[k].astype(np.uint8) for k in stream_names], axis=0)
    pair_st, pair_off = [], []
    for st in sts:
        offs = D.f1_offsets(st)
        for o in offs:
            pair_st.append(int(st))
            pair_off.append(int(o))
    np.savez_compressed(
        OUT / "f1_pack.npz",
        streams=streams,
        pair_st=np.array(pair_st, dtype=np.int32),
        pair_off=np.array(pair_off, dtype=np.int32),
    )

    # F2 pack
    wf = D.word_families()
    w_names = sorted(wf.keys())
    wk_parts, w_base, w_per, task_w, task_off = [], [], [], [], []
    cur = 0
    for wi, wn in enumerate(w_names):
        arr, per = wf[wn]
        wk_parts.append(arr[:per].astype(np.uint8))
        w_base.append(cur)
        w_per.append(int(per))
        for off in range(int(per)):
            task_w.append(wi)
            task_off.append(off)
        cur += int(per)
    np.savez_compressed(
        OUT / "f2_pack.npz",
        word_keys=np.concatenate(wk_parts),
        w_base=np.array(w_base, dtype=np.int32),
        w_per=np.array(w_per, dtype=np.int32),
        task_w=np.array(task_w, dtype=np.int32),
        task_off=np.array(task_off, dtype=np.int32),
    )

    # F3 phrases
    phrases = D.phrases()
    (OUT / "f3_phrases.json").write_text(json.dumps(phrases), encoding="utf-8")

    # Meta
    meta = {
        "registers": regs,
        "mu14": mu14.tolist(),
        "sd14": sd14.tolist(),
        "starts": sts,
        "n_starts": len(sts),
        "sect_starts": sect_sts,
        "f1_stream_names": stream_names,
        "f1_n_pairs": len(pair_st),
        "f1_total": len(stream_names) * len(pair_st) * 4,
        "f2_word_names": w_names,
        "f2_n_tasks": len(task_w),
        "f2_total": len(task_w) * len(sts) * 4,
        "f3_n_phrases": len(phrases),
        "f3_total": len(phrases) * 8 * len(sect_sts) * 2,
        "exact_supp": float(U.EXACT_SUPP),
        "p_rew_product": float(U.P_REW_PRODUCT),
        "lmt14_sha256": hashlib.sha256(lmt_dst.read_bytes()).hexdigest(),
        "lp2_sha256": hashlib.sha256(ct.astype(np.uint8).tobytes()).hexdigest(),
    }
    meta["k3_total_per_cons"] = meta["f1_total"] + meta["f2_total"] + meta["f3_total"]
    (OUT / "r58_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # Parity pack (64 trials per construction: 16 held-out EN plants + 16 atbash/sign=+1 plants + 32 random LP2 keys)
    th36 = np.load(LP / "data" / "panels" / "testhalves-r36.npz", allow_pickle=False)
    en_src = th36["EN_MODERN"].astype(np.int16)
    lm_atb = np.ascontiguousarray(lm_all[0][::-1, ::-1, ::-1])
    pdict = {}
    for cons in GPU_CONS:
        rng = random.Random(f"R58-parity|{cons}")
        cts, keys, signs, rmaps, c_pmax, c_arg = [], [], [], [], [], []
        for idx in range(64):
            sign = -1 if (idx % 2 == 0) else 1
            rmap = 1 if (idx % 4 >= 2) else 0
            if idx < 32:
                # Plant held-out EN text
                st = rng.randrange(0, len(en_src) - 320)
                P = [int(x) for x in en_src[st:st + 300]]
                if rmap == 1:
                    P = [28 - p for p in P]
                if cons == "V-PREFIX":
                    # encipher uses p + take(29) and d = 1 + (a + take(28)) % 28;
                    # for sign=+1 negate ONLY the take(29) shift positions, NOT take(28)!
                    d = VPF.encipher(P, rng.getrandbits(32))
                    C_ = d["C"][:240]
                    K_raw = list(d["K"][:KEY_NEED])
                    if len(K_raw) < KEY_NEED:
                        K_raw += [rng.randrange(29) for _ in range(KEY_NEED - len(K_raw))]
                    if sign == 1:
                        K_ = list(K_raw)
                        j_ = 0
                        K_[j_] = (-K_[j_]) % 29
                        j_ += 1
                        ci_ = 1
                        while ci_ < len(C_) and j_ < len(K_):
                            dv = 0
                            while ci_ < len(C_):
                                dv = (C_[ci_] - C_[ci_ - 1]) % 29
                                ci_ += 1
                                if dv != 0:
                                    break
                            if dv == 0 or j_ >= len(K_):
                                break
                            sh_j = j_
                            K_[sh_j] = (-K_[sh_j]) % 29
                            j_ += 1
                            t1 = -1
                            while j_ < len(K_):
                                kv = K_[j_]
                                j_ += 1
                                if kv < 28:
                                    t1 = kv
                                    break
                            if t1 < 0:
                                break
                            xv = (dv - 1 - t1) % 28
                            if xv == 27:
                                dv2 = 0
                                while ci_ < len(C_):
                                    dv2 = (C_[ci_] - C_[ci_ - 1]) % 29
                                    ci_ += 1
                                    if dv2 != 0:
                                        break
                                while j_ < len(K_):
                                    kv = K_[j_]
                                    j_ += 1
                                    if kv < 28:
                                        break
                    else:
                        K_ = K_raw
                elif cons == "V-PRODUCT":
                    d = VP.encipher(P[:240], rng.getrandbits(32))
                    C_ = d["C"][:240]
                    K_ = [(-k) % 29 if sign == 1 else k for k in d["K"][:KEY_NEED]]
                elif cons == "V-INTERVAL":
                    d = VI.encipher(P[:240], rng.getrandbits(32))
                    C_ = d["C"][:240]
                    K_ = [(-k) % 29 if sign == 1 else k for k in d["K"][:KEY_NEED]]
                else:
                    K_raw = H.rand_key(rng, KEY_NEED)
                    fn = C9.enc_null if cons == "V-NULL" else C9.enc_backstep
                    C_ = fn(P[:240], K_raw, H.EXACT_SUPP, rng)[:240]
                    K_ = [(-k) % 29 if sign == 1 else k for k in K_raw]
                if len(K_) < KEY_NEED:
                    K_ += [rng.randrange(29) for _ in range(KEY_NEED - len(K_))]
            else:
                st = sts[rng.randrange(len(sts))]
                C_ = [int(x) for x in ct[st:st + 240]]
                K_ = [rng.randrange(29) for _ in range(KEY_NEED)]

            # Decode with pure Python using exact same beam_w=16 and rmap (via flipped LM view)
            lm_eff = lm_atb if rmap == 1 else lm_all[0]
            if cons == "V-PREFIX":
                pl = U.decode_vprefix(C_, K_, sign=sign)
            elif cons == "V-PRODUCT":
                pl = U.decode_vproduct(C_, K_, sign=sign, lm=lm_eff, beam_w=16)
            elif cons == "V-INTERVAL":
                pl = U.decode_vinterval(C_, K_, sign=sign, lm=lm_eff, beam_w=16)
            elif cons == "V-NULL":
                pl = U.decode_vnull(C_, K_, sign=sign, lm=lm_eff, beam_w=16)
            elif cons == "V-BACK":
                pl = U.decode_vback(C_, K_, sign=sign, lm=lm_eff, beam_w=16)
            if rmap == 1:
                pl = [28 - p for p in pl]
            pm, ag, _ = U.score_panel(pl, lm_all, mu14, sd14)
            cts.append(C_[:240])
            keys.append(K_[:KEY_NEED])
            signs.append(sign)
            rmaps.append(rmap)
            c_pmax.append(pm)
            c_arg.append(ag)
        pdict[f"{cons}_cts"] = np.array(cts, dtype=np.uint8)
        pdict[f"{cons}_keys"] = np.array(keys, dtype=np.uint8)
        pdict[f"{cons}_signs"] = np.array(signs, dtype=np.int32)
        pdict[f"{cons}_rmaps"] = np.array(rmaps, dtype=np.int32)
        pdict[f"{cons}_pmax"] = np.array(c_pmax, dtype=np.float32)
        pdict[f"{cons}_arg"] = np.array(c_arg, dtype=np.int32)
    np.savez_compressed(OUT / "parity_pack.npz", **pdict)

    print(f"Packed to {OUT} in {time.time()-t0:.2f}s:")
    print(f"  F1={meta['f1_total']:,}  F2={meta['f2_total']:,}  F3={meta['f3_total']:,}  TOTAL={meta['k3_total_per_cons']:,}")
    print(f"  EN_LETTER mu/sd={mu14[12]:.6f}/{sd14[12]:.6f}  LA_LETTER={mu14[13]:.6f}/{sd14[13]:.6f}")


if __name__ == "__main__":
    main()

"""C23 Full-Candidate Neural Phase-Lock F-Interrupter Aligner (Tier E).

Scores EVERY non-word-final, non-doublet candidate `F` position (`c23_fint_solver --export-f-cands`)
under `KEEP(t_f)` vs `SKIP(t_f)` in one batched `roberta-large` + `gpt2-xl` + `ExactKeySegmenter` pass:
  - Plaintext P has IDENTICAL word count `W = m_hi - m_lo` under KEEP and SKIP (scored without rune-length bias).
  - De-skipped Key K (`s_22`) is scaled to common reference character length `L_ref = 0.5 * (L_keep + L_skip)`
    so the 1-rune length difference introduces zero sign or scale bias.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import c23_heavy_judge as HJ  # noqa: E402


def parse_orig_slots(cipher_text: str) -> tuple[list[int], list[dict]]:
    r2i = {r: i for i, r in enumerate(HJ.GP_RUNES)}
    C: list[int] = []
    slots: list[dict] = []
    cur_s, cur_l, next_ss, cur_ss = 0, 0, 1, 1
    for line in cipher_text.splitlines():
        if line.startswith("#"):
            continue
        for ch in line:
            if ch in r2i:
                if cur_l == 0:
                    cur_s = len(C)
                    cur_ss = next_ss
                C.append(r2i[ch])
                cur_l += 1
            elif ch in "-.":
                if cur_l > 0:
                    slots.append({"start": cur_s, "len": cur_l, "ss": cur_ss, "per": 1 if ch == "." else 0})
                    cur_l = 0
                next_ss = 1 if ch == "." else 0
    if cur_l > 0:
        slots.append({"start": cur_s, "len": cur_l, "ss": cur_ss, "per": 1})
    return C, slots


def adjudicate_all_f_candidates(
    cipher_text: str,
    fcands_json_path: str,
    judge: HJ.HeavyDualStreamJudge,
    seg: HJ.ExactKeySegmenter,
    r2s: dict[tuple[int, ...], list[str]],
    supp: float = 0.8074246,
) -> tuple[str, list[int]]:
    C_orig, orig_slots = parse_orig_slots(cipher_text)
    cands = json.load(open(fcands_json_path, "r", encoding="utf-8"))["cands"]
    if not cands:
        return cipher_text, []

    p_fulls: list[str] = []
    p_trips: list[tuple[str, str, str]] = []
    k_fulls: list[str] = []
    k_raw_scores: list[float] = []
    k_char_lens: list[int] = []

    for rec in cands:
        mf = int(rec["m_f"])
        for c_sub, p_sub, sl_sub in (
            (rec["c_keep"], rec["p_keep"], rec["slots_keep"]),
            (rec["c_skip"], rec["p_skip"], rec["slots_skip"]),
        ):
            lw, mw, rw = [], [], []
            foc_s, foc_e = 0, len(c_sub)
            for ws in sl_sub:
                r_slice = p_sub[ws["start"] : ws["start"] + ws["len"]]
                w_str = HJ.runes_to_word(r_slice, r2s)[0]
                if ws["ss"] == 1:
                    w_str = w_str.capitalize()
                if ws["per"] == 1:
                    w_str += "."
                om = int(ws["orig_m"])
                if om < mf - 3:
                    lw.append(w_str)
                elif om <= mf + 3:
                    if not mw:
                        foc_s = int(ws["start"])
                    foc_e = int(ws["start"]) + int(ws["len"])
                    mw.append(w_str)
                else:
                    rw.append(w_str)
            ls, ms, rs = " ".join(lw), " ".join(mw), " ".join(rw)
            p_fulls.append(" ".join(x for x in (ls, ms, rs) if x))
            p_trips.append((ls, ms, rs))
            kf, _, _, _, k_sc, k_clen = seg.reconstruct_key_parts(
                c_sub, p_sub, 0, len(c_sub), foc_s, foc_e, supp, gentle_oov=True
            )
            k_fulls.append(kf)
            k_raw_scores.append(k_sc)
            k_char_lens.append(k_clen)

    xl_p = judge.score_causal(p_fulls)
    mlm_p = judge.score_masked_spans(p_trips)
    xl_k = judge.score_causal(k_fulls)

    final_skips: set[int] = set()
    flips_keep_to_skip = 0
    flips_skip_to_keep = 0

    for idx, rec in enumerate(cands):
        i_k = 2 * idx
        i_s = 2 * idx + 1
        tf = int(rec["t_f"])
        wfst_skip = bool(rec["wfst_skip"])

        lk = float(max(1, k_char_lens[i_k]))
        ls = float(max(1, k_char_lens[i_s]))
        l_ref = 0.5 * (lk + ls)

        ck_len = float(max(1, len(rec["c_keep"])))
        cs_len = float(max(1, len(rec["c_skip"])))
        c_ref = 0.5 * (ck_len + cs_len)

        # Unbiased total-window naturalness in nats:
        # P has identical word count W in KEEP and SKIP; K char-7gram & segmenter/GPT-2 are scaled to common length.
        p_keep = 0.38 * xl_p[i_k] + 0.40 * mlm_p[i_k]
        p_skip = 0.38 * xl_p[i_s] + 0.40 * mlm_p[i_s]

        k7_keep = 0.36 * float(rec.get("k_char7_keep", 0.0)) * (c_ref / ck_len)
        k7_skip = 0.36 * float(rec.get("k_char7_skip", 0.0)) * (c_ref / cs_len)

        k_keep = (0.16 * xl_k[i_k] + 0.18 * k_raw_scores[i_k]) * (l_ref / lk)
        k_skip = (0.16 * xl_k[i_s] + 0.18 * k_raw_scores[i_s]) * (l_ref / ls)

        # Exact multi-null Bayes prior log(P(enciphered F) / P(null F)) = +0.56 * (n_null_skip - n_null_keep)
        dn_null = int(rec.get("n_null_skip", 1)) - int(rec.get("n_null_keep", 0))
        wfst_anchor = -0.30 if wfst_skip else 0.30
        tot_keep = p_keep + k7_keep + k_keep + 0.56 * dn_null + wfst_anchor
        tot_skip = p_skip + k7_skip + k_skip

        if tot_skip > tot_keep:
            final_skips.add(tf)
            if not wfst_skip:
                flips_keep_to_skip += 1
        else:
            if wfst_skip:
                flips_skip_to_keep += 1

    # Guard against emptying any slot if multiple F-candidates inside one short word were all marked skip
    for sl in orig_slots:
        st, ln = sl["start"], sl["len"]
        sk_in_slot = [st + j for j in range(ln) if (st + j) in final_skips]
        if len(sk_in_slot) >= ln:
            final_skips.remove(sk_in_slot[-1])

    print(
        f"[c23-fint-aligner] Evaluated all {len(cands)} F-candidates -> locked {len(final_skips)} skips "
        f"(+{flips_keep_to_skip} newly skipped, -{flips_skip_to_keep} unskipped)",
        flush=True,
    )

    out_words = []
    for sl in orig_slots:
        wc = [HJ.GP_RUNES[C_orig[sl["start"] + j]] for j in range(sl["len"]) if (sl["start"] + j) not in final_skips]
        if wc:
            out_words.append("".join(wc) + ("." if sl["per"] == 1 else "-"))
    deint_text = "\n".join("".join(out_words[i : i + 12]) for i in range(0, len(out_words), 12)) + "\n"
    return deint_text, sorted(final_skips)

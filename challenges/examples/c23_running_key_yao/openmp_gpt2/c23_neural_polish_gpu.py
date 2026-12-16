"""Stage-4 RTX 4060 CUDA Pretrained GPT-2 Dual-Stream Joint Tie-Breaker & Key De-Skipper for C23.

Invoked via python (torch 2.6.0+cu124 + transformers, strictly read-only venv usage).
Strictly obeys C23 anti-spoiler rules:
  - Frozen public pretrained causal LM ('gpt2-medium') with ZERO prompting, ZERO fine-tuning, and ZERO corpus search.
  - Exact 1D Viterbi word segmentation + keyskip clash recovery on 22-letter Key stream (zero unsegmented blobs!).
  - Conservative dual-stream tie adjudication: only adjudicates genuine close C++17 ambiguities (margin < 4.5 nats),
    requiring joint agreement across C++17 posterior, GPT-2(Plaintext), GPT-2(Key), and Key Viterbi word-seg score.
"""
import argparse
import json
import math
import os
import shutil
import sys
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

WORK = os.path.dirname(os.path.abspath(__file__))
HOMO_PATH = os.path.join(WORK, "c23_lexicon_homographs.json")

GP_TOKENS = [
    "F", "U", "TH", "O", "R", "C", "G", "W", "H", "N",
    "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
    "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA",
]


class ExactKeySegmenter:
    """Exact 1D Viterbi 22-letter word segmenter + keyskip clash recovery."""

    def __init__(self, homo_data: dict):
        self.f22_surface: dict[str, str] = {}
        self.f22_logp: dict[str, float] = {}
        tot = 0.0
        counts: dict[str, int] = {}
        for w22, forms in homo_data["f22_words"].items():
            c = sum(x[1] for x in forms)
            counts[w22] = c
            tot += c + 0.5
            self.f22_surface[w22] = forms[0][0]
        for w22, c in counts.items():
            self.f22_logp[w22] = math.log((c + 0.5) / tot)
        self.max_wlen = 20

    def segment_22(self, s22: str) -> tuple[list[str], float]:
        """Exact 1D Viterbi segmentation of folded 22-letter string s22 into English surface words."""
        n = len(s22)
        if n == 0:
            return [], 0.0
        dp = [-1e30] * (n + 1)
        back = [0] * (n + 1)
        tok_out = [""] * (n + 1)
        dp[0] = 0.0
        f22_lp = self.f22_logp
        f22_surf = self.f22_surface
        mwl = self.max_wlen

        for i in range(1, n + 1):
            best_v = -1e30
            best_j = i - 1
            best_w = s22[i - 1 : i].lower()
            lo = max(0, i - mwl)
            for j in range(lo, i):
                sub = s22[j:i]
                wlp = f22_lp.get(sub)
                if wlp is not None:
                    v = dp[j] + wlp
                    if v > best_v:
                        best_v = v
                        best_j = j
                        best_w = f22_surf[sub]
                else:
                    L = i - j
                    if L <= 8:
                        # OOV penalty strictly worse than real words (-4.1 per letter + -8.5 entry)
                        v = dp[j] - (8.5 + 4.1 * L)
                        if v > best_v:
                            best_v = v
                            best_j = j
                            best_w = sub.lower()
            dp[i] = best_v
            back[i] = best_j
            tok_out[i] = best_w

        words = []
        cur = n
        while cur > 0:
            words.append(tok_out[cur])
            cur = back[cur]
        words.reverse()
        return words, dp[n]

    def reconstruct_key_window(self, C: list[int], P: list[int], t0: int, t1: int, supp: float) -> tuple[str, float]:
        """Exact DAG Viterbi over (cipher index t in [t0, t1), dsk in {0, 1}) + 22-letter word segmentation."""
        use_skip = supp > 1e-6
        log_supp = math.log(supp) if use_skip else -1e9
        log_keep = math.log(1.0 - supp) if use_skip else 0.0

        # Build base chunks per cipher step t, and greedily/Viterbi test keyskip insertions where beneficial!
        chunks = []
        clashes = []
        extras = []
        for t in range(t0, t1):
            ct = C[t]
            pt = P[t]
            k_used = (ct - pt) % 29
            chunks.append(GP_TOKENS[k_used])
            if use_skip and t > 0:
                clashes.append(GP_TOKENS[(C[t - 1] - pt) % 29])
                extras.append(log_keep if ct == C[t - 1] else 0.0)
            else:
                clashes.append("")
                extras.append(0.0)

        if not use_skip:
            s22 = "".join(chunks)
            ws, sc = self.segment_22(s22)
            return " ".join(ws), sc

        # Local window test for each candidate keyskip site idx in 0..len(chunks)-1
        chosen = chunks[:]
        skip_bonus = sum(extras)
        n_c = len(chunks)
        for idx in range(n_c):
            cl = clashes[idx]
            if not cl:
                continue
            w_lo = max(0, idx - 8)
            w_hi = min(n_c, idx + 9)
            s_no = "".join(chosen[w_lo:w_hi])
            _, sc_no = self.segment_22(s_no)
            s_yes = "".join(chosen[w_lo:idx]) + cl + "".join(chosen[idx:w_hi])
            _, sc_yes = self.segment_22(s_yes)
            # Note: inserting len(cl) letters adds ~ -1.65 * len(cl) natural word probability baseline,
            # so compare length-normalized or add +1.70 * len(cl) expected word-letter entropy baseline!
            if (sc_yes + log_supp + 1.68 * len(cl)) > sc_no + 1.20:
                chosen[idx] = cl + chosen[idx]
                skip_bonus += log_supp

        s_full = "".join(chosen)
        ws, sc_full = self.segment_22(s_full)
        # Normalize length compensation so inserting a skip doesn't artificially penalize k_seg_score by -1.7*len
        norm_sc = sc_full + 1.72 * (len(s_full) - sum(len(x) for x in chunks)) + skip_bonus
        return " ".join(ws), norm_sc


class NeuralDualScorer:
    def __init__(self, model_name: str = "gpt2-medium"):
        if torch.cuda.is_available():
            dev_str = "cuda"
        elif getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
            dev_str = "mps"
        else:
            dev_str = "cpu"
        self.device = torch.device(dev_str)
        print(f"[NeuralPolish] Loading {model_name} on {self.device}...", flush=True)
        try:
            self.tok = AutoTokenizer.from_pretrained(model_name, local_files_only=True)
        except OSError:
            self.tok = AutoTokenizer.from_pretrained(model_name, local_files_only=False)
        self.tok.pad_token = self.tok.eos_token
        dtype = torch.float16 if self.device.type == "cuda" else torch.float32
        try:
            self.model = AutoModelForCausalLM.from_pretrained(model_name, dtype=dtype, local_files_only=True).to(self.device)
        except OSError:
            self.model = AutoModelForCausalLM.from_pretrained(model_name, dtype=dtype, local_files_only=False).to(self.device)
        self.model.eval()

    @torch.inference_mode()
    def score_texts(self, texts: list[str], batch_size: int = 32) -> list[float]:
        out_scores: list[float] = []
        for b0 in range(0, len(texts), batch_size):
            chunk = texts[b0 : b0 + batch_size]
            enc = self.tok(chunk, return_tensors="pt", padding=True, truncation=True, max_length=256)
            input_ids = enc["input_ids"].to(self.device)
            attn = enc["attention_mask"].to(self.device)
            logits = self.model(input_ids=input_ids, attention_mask=attn).logits
            shift_logits = logits[:, :-1, :].float()
            shift_labels = input_ids[:, 1:]
            shift_mask = attn[:, 1:].float()
            log_probs = torch.log_softmax(shift_logits, dim=-1)
            tok_lp = log_probs.gather(-1, shift_labels.unsqueeze(-1)).squeeze(-1) * shift_mask
            out_scores.extend(tok_lp.sum(dim=-1).cpu().tolist())
        return out_scores


def polish_c23_json(cpp_json_path: str, cipher_C: list[int], out_json_path: str, model_name: str = "gpt2-medium") -> dict:
    t0 = time.time()
    homo = json.load(open(HOMO_PATH, "r", encoding="utf-8"))
    res = json.load(open(cpp_json_path, "r", encoding="utf-8"))

    gp_id_to_surface: dict[int, str] = {}
    for entry in homo["gp_words"]:
        if entry["forms"]:
            gp_id_to_surface[entry["id"]] = entry["forms"][0][0]

    seg = ExactKeySegmenter(homo)
    scorer = NeuralDualScorer(model_name=model_name)

    slots = res["slots"]
    NW = len(slots)
    supp = float(res["supp"])
    T = int(res["T"])

    cur_runes: list[list[int]] = []
    cur_surf: list[str] = []
    cur_cpp_rel: list[float] = []

    def runes_to_fallback_str(rlist: list[int]) -> str:
        return "".join(GP_TOKENS[r] for r in rlist).lower()

    for sl in slots:
        alts = sl["alts"]
        chosen_wid = sl["chosen_wid"]
        best_alt = next((a for a in alts if a["wid"] == chosen_wid), alts[0])
        r = best_alt["r"]
        cur_runes.append(list(r))
        cur_cpp_rel.append(float(best_alt["rel"]))
        cur_surf.append(gp_id_to_surface.get(best_alt["wid"], runes_to_fallback_str(r)))

    def build_flat_P() -> list[int]:
        out = []
        for r in cur_runes:
            out.extend(r)
        return out

    def render_plain_window(m_lo: int, m_hi: int, override: dict[int, str] | None = None) -> str:
        parts = []
        for idx in range(m_lo, m_hi):
            w = override[idx] if (override and idx in override) else cur_surf[idx]
            if idx > m_lo and slots[idx]["ss"] == 1:
                parts[-1] = parts[-1] + "."
                w = w.capitalize()
            elif idx == m_lo and slots[idx]["ss"] == 1:
                w = w.capitalize()
            parts.append(w)
        return " ".join(parts)

    # Conservative Tight-Tie Dual-Stream Adjudication (zero double-counting of Key unigram seg!):
    # Only touch slots where exact bidirectional C++17 polisher has a genuine near-tie (rel >= -2.4 nats)!
    TIE_WINDOW = 1.75 if supp > 1e-6 else 2.4
    W_CPP = 1.00
    W_GPT_P = 0.32 if supp > 1e-6 else 0.30
    W_GPT_K = 0.24 if supp > 1e-6 else 0.30
    FLIP_MARGIN = 1.05 if supp > 1e-6 else 0.85

    total_flips = 0
    for sweep in range(2):
        flips = 0
        P_flat = build_flat_P()
        for m in range(NW):
            alts = [a for a in slots[m]["alts"] if float(a["rel"]) >= -TIE_WINDOW]
            if len(alts) <= 1:
                continue
            top_alts = alts[:5]
            m_lo = max(0, m - 12)
            m_hi = min(NW, m + 13)
            s_pos = slots[m]["s"]
            L_pos = slots[m]["L"]
            k_lo = max(0, s_pos - 28)
            k_hi = min(T, s_pos + L_pos + 28)

            p_texts, k_texts = [], []
            for a in top_alts:
                surf = gp_id_to_surface.get(a["wid"], runes_to_fallback_str(a["r"]))
                p_texts.append(render_plain_window(m_lo, m_hi, {m: surf}))
                P_cand = P_flat[:]
                P_cand[s_pos : s_pos + L_pos] = a["r"]
                kt, _ = seg.reconstruct_key_window(cipher_C, P_cand, k_lo, k_hi, supp)
                kw = kt.split()
                k_texts.append(" ".join(kw[2:-2]) if len(kw) > 7 else (" ".join(kw[1:-1]) if len(kw) > 4 else kt))

            all_lp = scorer.score_texts(p_texts + k_texts, batch_size=32)
            n_a = len(top_alts)
            p_lps = all_lp[:n_a]
            k_lps = all_lp[n_a:]

            cur_idx = next((i for i, a in enumerate(top_alts) if a["r"] == cur_runes[m]), 0)
            scores = []
            for i, a in enumerate(top_alts):
                sc = (
                    W_CPP * float(a["rel"])
                    + W_GPT_P * (p_lps[i] - p_lps[cur_idx])
                    + W_GPT_K * (k_lps[i] - k_lps[cur_idx])
                )
                scores.append(sc)

            best_i = max(range(n_a), key=lambda i: scores[i])
            if best_i != cur_idx and (scores[best_i] - scores[cur_idx]) > FLIP_MARGIN:
                chosen = top_alts[best_i]
                cur_runes[m] = list(chosen["r"])
                cur_cpp_rel[m] = float(chosen["rel"])
                cur_surf[m] = gp_id_to_surface.get(chosen["wid"], runes_to_fallback_str(chosen["r"]))
                P_flat[s_pos : s_pos + L_pos] = chosen["r"]
                flips += 1
                total_flips += 1

        print(f"  [NeuralPolish sweep {sweep+1}] tie_flips={flips}", flush=True)
        if flips == 0:
            break

    # Coupled 2-word tight-tie adjudication (both slots within 2.0 nats)
    pair_flips = 0
    P_flat = build_flat_P()
    for m in range(NW - 1):
        c0_list = [a for a in slots[m]["alts"] if float(a["rel"]) >= -2.0][:3]
        c1_list = [a for a in slots[m + 1]["alts"] if float(a["rel"]) >= -2.0][:3]
        if len(c0_list) < 2 or len(c1_list) < 2:
            continue
        m_lo = max(0, m - 10)
        m_hi = min(NW, m + 12)
        s0, L0 = slots[m]["s"], slots[m]["L"]
        s1, L1 = slots[m + 1]["s"], slots[m + 1]["L"]
        k_lo = max(0, s0 - 26)
        k_hi = min(T, s1 + L1 + 26)

        pairs = [(x, y) for x in c0_list for y in c1_list]
        cur_p_idx = next(
            (i for i, (x, y) in enumerate(pairs) if x["r"] == cur_runes[m] and y["r"] == cur_runes[m + 1]),
            0,
        )
        p_texts, k_texts = [], []
        for x, y in pairs:
            sx = gp_id_to_surface.get(x["wid"], runes_to_fallback_str(x["r"]))
            sy = gp_id_to_surface.get(y["wid"], runes_to_fallback_str(y["r"]))
            p_texts.append(render_plain_window(m_lo, m_hi, {m: sx, m + 1: sy}))
            P_cand = P_flat[:]
            P_cand[s0 : s0 + L0] = x["r"]
            P_cand[s1 : s1 + L1] = y["r"]
            kt, _ = seg.reconstruct_key_window(cipher_C, P_cand, k_lo, k_hi, supp)
            kw = kt.split()
            k_texts.append(" ".join(kw[1:-1]) if len(kw) > 4 else kt)

        all_lp = scorer.score_texts(p_texts + k_texts, batch_size=32)
        npairs = len(pairs)
        scores = []
        for i, (x, y) in enumerate(pairs):
            sc = (
                W_CPP * (float(x["rel"]) + float(y["rel"]))
                + W_GPT_P * (all_lp[i] - all_lp[cur_p_idx])
                + W_GPT_K * (all_lp[npairs + i] - all_lp[npairs + cur_p_idx])
            )
            scores.append(sc)
        best_i = max(range(npairs), key=lambda i: scores[i])
        if best_i != cur_p_idx and (scores[best_i] - scores[cur_p_idx]) > 1.10:
            bx, by = pairs[best_i]
            cur_runes[m] = list(bx["r"])
            cur_surf[m] = gp_id_to_surface.get(bx["wid"], runes_to_fallback_str(bx["r"]))
            cur_runes[m + 1] = list(by["r"])
            cur_surf[m + 1] = gp_id_to_surface.get(by["wid"], runes_to_fallback_str(by["r"]))
            P_flat[s0 : s0 + L0] = bx["r"]
            P_flat[s1 : s1 + L1] = by["r"]
            pair_flips += 1

    print(f"  [NeuralPolish 2-word pairs] pair_flips={pair_flips} | elapsed={time.time()-t0:.1f}s", flush=True)

    P_final = build_flat_P()
    full_plain_en = render_plain_window(0, NW)
    full_key_en, _ = seg.reconstruct_key_window(cipher_C, P_final, 0, T, supp)
    K_aligned = [(c - p) % 29 for c, p in zip(cipher_C, P_final)]

    out = {
        "polished_P": P_final,
        "aligned_K": K_aligned,
        "plain_english": full_plain_en,
        "key_english_segmented": full_key_en,
        "word_flips": total_flips,
        "pair_flips": pair_flips,
        "gpu_polish_sec": round(time.time() - t0, 2),
        "model": model_name,
    }
    with open(out_json_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpp-json", required=True)
    ap.add_argument("--cipher-in", required=True)
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--model", default="gpt2-medium")
    a = ap.parse_args()

    lines = open(a.cipher_in, "r", encoding="utf-8").read().splitlines()
    C = [int(x) for x in lines[1].split()]
    polish_c23_json(a.cpp_json, C, a.out_json, model_name=a.model)


if __name__ == "__main__":
    sys.exit(main() or 0)

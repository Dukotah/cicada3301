"""Process-isolated GPU Dual-Stream Neural Judge CLI (`align-f`, `fusion`, `tierc-adj`).

Running GPU neural scoring in an isolated subprocess guarantees 100% host-RAM and GDDR6 release
between C++17 lattice stages and PyTorch stages (safe on 16 GB RAM hosts and large workstations alike).
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
VDEL_DIR = os.path.join(ROOT, "vdelete")
for p in (HERE, VDEL_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

import c23_fint_aligner as FA  # noqa: E402
import c23_heavy_judge as HJ  # noqa: E402


def write_key_transcript(
    out_key_path: str, C: list[int], P: list[int], supp: float, seg: HJ.ExactKeySegmenter | None, cross_lang: bool
) -> None:
    k_aligned = [(c - p) % 29 for c, p in zip(C, P)]
    k_runes = "".join(HJ.GP_RUNES[x] for x in k_aligned)
    if not cross_lang and seg is not None:
        chunks = []
        for t0 in range(0, len(C), 200):
            t1 = min(len(C), t0 + 200)
            kf, _, _, _, _, _ = seg.reconstruct_key_parts(C, P, t0, t1, t0, t1, supp)
            chunks.append(kf)
        body = "\n".join(chunks)
    else:
        raw22 = "".join(HJ.GP_TOKENS[x].lower() for x in k_aligned)
        body = "\n".join(raw22[i : i + 96] for i in range(0, len(raw22), 96))
    with open(out_key_path, "w", encoding="utf-8") as f:
        f.write(f"[Recovered Key Stream]\n{body}\n\n[Aligned Key Runes]\n{k_runes}\n")


def load_vdel_bridges(homo: dict, r2s: dict) -> list[tuple[int, str, tuple[int, ...], float]]:
    tot = sum(sum(f[1] for f in e["forms"]) for e in homo["gp_words"]) + 1.0
    lp_del = math.log(0.187)
    bridges, c1, c2 = [], 0, 0
    for wid, e in enumerate(homo["gp_words"][:2500]):
        runes = tuple(e["runes"])
        wlen = len(runes)
        cnt = max(1, sum(x[1] for x in e.get("forms", [])))
        lu = math.log(cnt / tot)
        surf = (r2s.get(runes) or ["".join(HJ.GP_TOKENS[x].lower() for x in runes)])[0]
        if wlen == 1 and c1 < 3 and runes[0] in (24, 10, 3):
            bridges.append((wid, surf, runes, lp_del + lu))
            c1 += 1
        elif wlen == 2 and c2 < 26 and lu > -8.2:
            bridges.append((wid, surf, runes, 2.0 * lp_del + lu))
            c2 += 1
    return bridges


def main():
    ap = argparse.ArgumentParser(description="Isolated GPU Dual-Stream Neural Judge CLI")
    ap.add_argument("--task", required=True, choices=["align-f", "fusion", "tierc-adj"])
    ap.add_argument("--homo", required=True)
    ap.add_argument("--repo-root", default="")
    ap.add_argument("--cipher", default="")
    ap.add_argument("--fcands", default="")
    ap.add_argument("--out-cipher", default="")
    ap.add_argument("--fusion", default="")
    ap.add_argument("--cross-lang-key", action="store_true")
    ap.add_argument("--out-plain", default="")
    ap.add_argument("--out-key", default="")
    ap.add_argument("--lat", default="")
    ap.add_argument("--out-json", default="")
    a = ap.parse_args()

    repo_root = a.repo_root or HJ.find_repo_root(ROOT)
    homo = json.load(open(a.homo, "r", encoding="utf-8"))
    r2s = HJ.build_rune_to_surfaces(homo, repo_root)
    seg = None if a.cross_lang_key else HJ.ExactKeySegmenter(homo)
    judge = HJ.HeavyDualStreamJudge("roberta-large", "gpt2-xl")

    if a.task == "align-f":
        cip_txt = open(a.cipher, "r", encoding="utf-8").read()
        deint_txt, skips = FA.adjudicate_all_f_candidates(cip_txt, a.fcands, judge, seg, r2s)
        open(a.out_cipher, "w", encoding="utf-8").write(deint_txt)
        if a.out_json:
            json.dump({"skipped_f_indices": skips, "count": len(skips)}, open(a.out_json, "w", encoding="utf-8"))
    elif a.task == "fusion":
        fus = json.load(open(a.fusion, "r", encoding="utf-8"))
        res = HJ.adjudicate_fusion(fus, judge, seg, r2s, cross_lang_key=a.cross_lang_key)
        open(a.out_plain, "w", encoding="utf-8").write(res["plaintext_runes_formatted"])
        if a.out_key:
            write_key_transcript(a.out_key, list(fus["C"]), list(res["final_P"]), float(fus["supp"]), seg, a.cross_lang_key)
    elif a.task == "tierc-adj":
        import tierc_mlm_proposer as TMP
        import tierc_neural_pingpong as TNP

        lat = json.load(open(a.lat, "r", encoding="utf-8"))
        krec = TNP.SubseqKeyReconstructor(homo, max_words=50000)
        bridges = load_vdel_bridges(homo, r2s)
        proposer = TMP.MaskedSubseqProposer(homo)
        adj = TNP.adjudicate_subseq_round(lat, judge, krec, r2s, bridges, proposer=proposer)
        json.dump(adj, open(a.out_json, "w", encoding="utf-8"))


if __name__ == "__main__":
    main()

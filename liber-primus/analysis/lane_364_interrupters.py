"""What an interrupter is for: read the skip rule off the two solved Vigenere pages and compare with the F runes it
did not choose.

K-OPEN-09 has been open on the solved pages' skip structure since the map began, and 03.jpg is now an exact object:
394 runes, key DIVINITY, seven interrupters under the rig's own beam.  Three rules are worth separating, because two of
them change how the body must be attacked: an interrupter hides a would-be repeat (which would make the corpus's
anti-repeat property (K-COR-16, K-COR-68) a property of this rule rather than of the cipher); an interrupter marks a
word or line boundary (which would make the separators redundant and let a decoder localise them); or an interrupter
simply writes a plaintext F that the key does not consume.  The rig's beam decides which F runes are interrupters and
which are ordinary ciphertext, so the control is internal and strong: the F runes the beam rejected are the same runes
in the same page, so any statistic that separates the two sets is a property of the choice.  Same measurement on
14.jpg under FIRFUMFERENFE.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

sys.path.insert(0, os.path.join(m264.LP, "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

NAMES = ["F", "U", "TH", "O", "R", "C", "G", "W", "H", "N", "I", "J", "EO", "P", "X", "S", "T", "B", "E", "M",
         "L", "NG", "OE", "D", "A", "AE", "Y", "IA", "EA"]
PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]


def profile(runes_text, interrupters, plaintext):
    """statistics of the interrupter positions and of the F runes rejected as ordinary ciphertext"""
    chars = list(runes_text)
    f_positions = [i for i, ch in enumerate(chars) if ch == gp.INTERRUPTER]
    chosen = {f_positions[k] for k in interrupters if k < len(f_positions)}
    rows = {"chosen": [], "rejected": []}
    # where each plaintext rune came from: walk the page, emitting on non-interrupters
    j, emitted = 0, []
    for i, ch in enumerate(chars):
        if not gp.RUNE_TO_IDX.get(ch) and gp.RUNE_TO_IDX.get(ch) != 0:
            continue
        if i in chosen:
            emitted.append((i, None))
            continue
        emitted.append((i, j))
        j += 1
    p = [gp.RUNE_TO_IDX[c] for c in plaintext if c in gp.RUNE_TO_IDX]
    for label, group in (("chosen", chosen), ("rejected", set(f_positions) - chosen)):
        for i in sorted(group):
            prev = chars[i - 1] if i > 0 else ""
            nxt = chars[i + 1] if i + 1 < len(chars) else ""
            k = next((e for e in emitted if e[0] == i), None)
            pj = k[1] if k else None
            # the plaintext runes either side of this slot, read from the emitted sequence
            pos = next((n for n, e in enumerate(emitted) if e[0] == i), None)
            pl_before = p[pos - 1] if pos and pos - 1 < len(p) else None
            pl_after = p[pos] if pos is not None and pos < len(p) else None
            rows[label].append({"pos": i, "prev": prev, "next": nxt,
                                "prev_is_sep": prev in "•⁘⁜", "next_is_sep": nxt in "•⁘⁜",
                                "next_is_newline": nxt == "\n",
                                "plain_doublet_across": (pl_before is not None and pl_after is not None
                                                         and pl_before == pl_after),
                                "ct_doublet_across": prev == nxt and prev != ""})
    return rows


def summarise(rows, label):
    out = {}
    for key in ("prev_is_sep", "next_is_sep", "next_is_newline", "plain_doublet_across", "ct_doublet_across"):
        out[key] = sum(1 for r in rows[label] if r[key])
    out["n"] = len(rows[label])
    return out


def main():
    out = {}
    for label, keyword in PAGES:
        page = corpus.page_by_label(label)
        idxs = gp.runes_to_indices(page["runes"])
        stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(idxs))
        r = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
        rows = profile(page["runes"], r["interrupters"], r["plaintext"])
        rec = {"page": label, "key": keyword, "n_interrupters": r["n_interrupters"],
               "score_norm": round(r["score_norm"], 3),
               "plaintext_head": r["plaintext"][:90],
               "chosen": summarise(rows, "chosen"), "rejected": summarise(rows, "rejected"),
               "chosen_positions": [x["pos"] for x in rows["chosen"]],
               "rejected_positions": [x["pos"] for x in rows["rejected"]][:20],
               "chosen_detail": rows["chosen"][:10]}
        out[label] = rec
        print("==", label, "key", keyword, "interrupters", r["n_interrupters"], "score", round(r["score_norm"], 3))
        print("   plaintext:", r["plaintext"][:110])
        print("   chosen  :", rec["chosen"])
        print("   rejected:", rec["rejected"])
        print("   chosen positions:", rec["chosen_positions"])
        print("   detail:", json.dumps(rec["chosen_detail"], ensure_ascii=False))
    with open(os.path.join(m264.LP, "analysis", "lane_364_interrupters.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

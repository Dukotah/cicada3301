"""Is an interrupter the plaintext F itself? Print the decoded context of each one on 03.jpg.

Lane 364 established where the seven interrupters sit but not what they are, and the decode it read is F-less:
it reads WHOINDTHEIRWAY where the sentence is "those who find their way", so the F of FIND is not in the output.  If an
interrupter is simply the plaintext F written as a bare rune - consumes no key step, emits nothing, and the letter is
restored by the reader - then every interrupter sits exactly where an English word needs an F, and that is decidable
per position by printing the decoded word with the slot marked.  This prints, for every interrupter, the two words it
falls between or inside, with the slot marked, so the rule can be read off the page instead of assumed.  Same for
14.jpg's two interrupters.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_264_lp2_prime_scan as m264  # noqa: E402
import lane_277_master_gpos as m277  # noqa: E402

sys.path.insert(0, os.path.join(m264.LP, "src"))
from lp import corpus, gematria as gp, solve, ciphers  # noqa: E402

PAGES = [("03.jpg", "DIVINITY"), ("14.jpg", "FIRFUMFERENFE")]


def contexts(runes_text, interrupters, plaintext, stream, width=14):
    """for each interrupter, the decrypted text around its slot with word separators shown as '|'"""
    chars = list(runes_text)
    f_positions = [i for i, ch in enumerate(chars) if ch == gp.INTERRUPTER]
    chosen = {f_positions[k]: k for k in interrupters if k < len(f_positions)}
    # walk the page, decrypting as we go; an interrupter emits nothing and consumes no key step
    out_chars, j = [], 0
    for i, ch in enumerate(chars):
        if i in chosen:
            out_chars.append(("MARK", chosen[i], i))
            continue
        if ch in gp.RUNE_TO_IDX:
            c = gp.RUNE_TO_IDX[ch]
            p = (c - stream[j]) % gp.N
            j += 1
            out_chars.append(("T", gp.IDX_TO_TRANS[p], i))
        elif ch in "•⁘⁜":
            out_chars.append(("T", "|", i))
        elif ch == "\n":
            out_chars.append(("T", "/", i))
    rows = []
    for pos, (kind, mark, f_index) in enumerate(out_chars):
        if kind != "MARK":
            continue
        left = "".join(str(c[1]) for c in out_chars[max(0, pos - width):pos])
        right = "".join(str(c[1]) for c in out_chars[pos + 1:pos + 1 + width])
        # the word the slot falls in
        lw = left.split("|")[-1].replace("/", "")
        rw = right.split("|")[0].replace("/", "")
        rows.append({"slot": pos, "ct_pos": f_index, "left": left, "right": right,
                     "word_with_F": lw + "F" + rw})
    return rows


def main():
    out = {}
    for label, keyword in PAGES:
        page = corpus.page_by_label(label)
        idxs = gp.runes_to_indices(page["runes"])
        stream = ciphers.repeat_key(gp.keyword_to_indices(keyword), len(idxs))
        rig = solve.find_interrupters(page["runes"], stream, sign=-1, beam_width=600)
        print("==", label, "interrupters", rig["n_interrupters"], "F in decode:",
              rig["plaintext"].count("F"), flush=True)
        rows = contexts(page["runes"], rig["interrupters"], rig["plaintext"], stream)
        for r in rows:
            print("   ...%s[F]%s...   word with F: %s" % (r["left"], r["right"], r["word_with_F"]), flush=True)
        out[label] = {"n": rig["n_interrupters"], "decode_has_F": rig["plaintext"].count("F"), "rows": rows}
    with open(os.path.join(m264.LP, "analysis", "lane_367_interrupter_context.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()

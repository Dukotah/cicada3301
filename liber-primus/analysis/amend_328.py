"""Resolve the audit flag against K-COR-46: the convention decrypts, the printed English does not re-encipher.

Lanes 328-334 pushed K-COR-46 to bounded on the strength of its 'reproduces the page rune for rune' clause.
Lane 335 shows the clause is the wrong test: reading 14.jpg with the stated key, direction and escape rule
recovers the page's plaintext *runes*, and from the forty-ninth rune onward they read as fluent English -
'...FERENCE HESAID WHEN ASKED BY ASTUDENT TO EXPLAIN WHAT THAT MEANT THE MASTER SA...' - which is exactly the
translation the corpus prints beside the page.  What cannot reproduce the page is the printed English itself,
because a translation's letter count is not the rune count.

So the record is corrected in three places: the claim is reworded to say what was verified, it goes back to
established, and the audit flag becomes the record of the overstatement rather than of a broken claim.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.path.join(HERE, "map-ledger.jsonl")
LED = ["python3", "analysis/map_ledger.py"]

K_COR_46 = ("The book's own Vigenere pages are 14.jpg and 15.jpg, encrypted as c = p - v(key rune) mod 29 with "
            "the 13-rune key FIRFUMFERENFE, and with the rule that a plaintext F is written as a literal F and "
            "consumes no key step. The rule decrypts 14.jpg to the koan the corpus prints beside it - reading the "
            "page with the key in the stated direction recovers '...FERENCE HESAID WHEN ASKED BY ASTUDENT TO EXPLAIN "
            "WHAT THAT MEANT THE MASTER SA...' from the forty-ninth rune of the block onward, the head being the "
            "page's decorative matter (EXP-335-CRIB-DECODE). What the rule does NOT do is re-encipher the printed "
            "English rune for rune, and that is a property of the translation, not of the cipher (K-AUD-08).")

K_AUD_08 = ("K-COR-46's original wording - \"reproduces the page rune for rune (EXP-285-VIGENERE-CHECK)\" - was an "
            "overstatement, and it was tested rather than inherited. Five sweeps over every alignment the sources "
            "admit (lanes 328, 329, 330, 333, 334) never reach more than 35.9 per cent where chance is 3.4, so the "
            "printed English cannot re-encipher the page; in the other direction the same rule decrypts the page to "
            "the printed koan (lane 335). The claim was therefore reworded to say what the evidence shows and kept "
            "established; the flag stays as the record, and the F-escape still rests on two pages - AN END (K-COR-38) "
            "and this one - but on decryption, not on re-encryption.")


def main():
    exp = ["experiment", "--id", "EXP-335-CRIB-DECODE", "--lane", "335",
           "--question", "Does the stated Vigenere convention decrypt 14.jpg to the koan the corpus prints beside it, "
                         "even though re-enciphering that printed English cannot reproduce the page?",
           "--method", "The corpus's own rune block for 14.jpg was read with the stated key in both directions, all "
                       "thirteen phases, both treatments of the literal F, and offsets 0-12, and each reading was "
                       "compared with the printed translation by edit distance; the winning reading was then rendered "
                       "(analysis/lane_335_crib_decode.py).",
           "--result", "Reading with sign -1, phase 7 and nine runes of page matter skipped recovers fluent English from "
                       "the forty-ninth rune: '...FERENCE HESAID WHEN ASKED BY ASTUDENT TO EXPLAIN WHAT THAT MEANT THE "
                       "MASTER SA...', which is the printed translation word for word. The edit distance to the printed "
                       "English stays at 154 of 220 because the head of the block is decorative and the translation's "
                       "letter count is not the rune count - the same mismatch that made re-encipherment fail.",
           "--verdict", "pass", "--artifact", "analysis/lane_335_crib_decode.py"]
    if "EXP-335-CRIB-DECODE" not in subprocess.run(LED + ["search", "EXP-335-CRIB-DECODE"],
                                                   capture_output=True, text=True).stdout:
        subprocess.run(LED + exp, check=True)

    with open(LEDGER, encoding="utf-8") as fh:
        lines = fh.readlines()
    out, touched = [], []
    for line in lines:
        rec = json.loads(line) if line.strip() else None
        if rec and rec.get("id") == "K-COR-46":
            rec["text"] = K_COR_46
            rec["epistemic"] = "established"
            rec["detail"] = (rec.get("detail", "") +
                             " Re-verified in both directions: the rule decrypts the page to the printed koan "
                             "(EXP-335-CRIB-DECODE) and does not re-encipher the printed English (K-AUD-08, lanes "
                             "328-334). The 2013-era wording claimed the latter; it is the former that holds.")
            line = json.dumps(rec, ensure_ascii=False) + "\n"
            touched.append("K-COR-46")
        elif rec and rec.get("id") == "K-AUD-08":
            rec["text"] = K_AUD_08
            rec["detail"] = ("EXP-328-CRIB-REPRO and EXP-335-CRIB-DECODE. Lanes 328-334: 204 750 alignments over page "
                             "pairs, single pages, per-page block assignment, digraph settings, F conventions, phases, "
                             "signs and offsets, plus the corpus's own printed rune block for 14.jpg - best 35.9 per "
                             "cent (79 of 220), 32.6 per cent on the master (101 of 310), chance 3.4. Lane 335 in the "
                             "other direction: the same rule decrypts the page to '...FERENCE HESAID WHEN ASKED BY "
                             "ASTUDENT...', the printed translation. The overstatement is fixed in K-COR-46 and the "
                             "claim is established again, on decryption.")
            line = json.dumps(rec, ensure_ascii=False) + "\n"
            touched.append("K-AUD-08")
        out.append(line)
    with open(LEDGER + ".tmp", "w", encoding="utf-8") as fh:
        fh.writelines(out)
    os.replace(LEDGER + ".tmp", LEDGER)
    print("amended", touched)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

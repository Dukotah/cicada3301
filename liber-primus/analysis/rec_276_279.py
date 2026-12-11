"""Record lanes 276-279: magic square, master numbering, transcription identity, D-vs-M."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-276-MAGICSQUARE", lane="276",
         question="Can the page-16 magic square be read as text?",
         method="Parse both 5x5 blocks the corpus markdown carries, verify their arithmetic, then read each grid five ways "
                "through five traversals: value mod 29, digit sum mod 29, quotient/remainder mod 29, and the table's own base-60 "
                "notation, scoring every rune sequence with the English bigram table (analysis/lane_276_magic_square.py).",
         result="Both grids are real: the 3301 square has all ten lines at 3301, and the corpus also carries a second 5x5 whose ten "
                "lines are all 1033, which the map did not record. No reading is English: the best of all forty readings is -4.42 "
                "(the 1033 grid transposed mod 29) and the 3301 grid's best is -5.09, against -2.74 for the planted English control. "
                "The mod-29 readings merely mirror the grids' own symmetry.",
         verdict="negative", artifact="analysis/lane_276_magic_square.py"),
    dict(id="EXP-277-MASTER-GPOS", lane="277",
         question="What does a global rune position mean in this tree, and what sits at gpos 9877?",
         method="Parse data/sources/rtkd_master.txt by its own delimiters (page %, line /, word -, clause ., paragraph &, "
                "segment $, chapter §) into pages and number every rune, then read the master and the per-page lineage at the "
                "disputed position (analysis/lane_277_master_gpos.py).",
         result="The master is 73 pages and 15933 runes, and page 66 is correctly empty (the silent page). Under the master's own "
                "numbering gpos 9877 is page 45, rune 50 of that page, and it is ᚷ with ᛞ (D) at 9876 - not a D/M position. Under the "
                "per-page lineage's numbering gpos 9877 is ᛗ (M) with ᛞ immediately after it at 9878, which is exactly the D/M pair "
                "K-OPEN-06 describes. The claim's position is therefore in the per-page numbering, not the master's.",
         verdict="pass", artifact="analysis/lane_277_master_gpos.py"),
    dict(id="EXP-278-TRANSCRIPTION", lane="278",
         question="Do the master and the per-page lineage disagree on any rune at all?",
         method="Concatenate the per-page files in printed order, align the full 15933-rune master against the 13136-rune per-page "
                "stream with a longest-common-subsequence diff, and test the page mapping by summing the master's per-page rune "
                "counts against each file (analysis/lane_278_transcription_diff.py).",
         result="One diff block and zero substitutions: the per-page stream is the master from rune 2798 onward, 13136 of 13136 "
                "runes identical in order. The master's first 2797 runes are pages 1-15, so the per-page file labels are offset by "
                "exactly 16 pages, and all 9 page ranges match the master's rune sums exactly. The two in-tree lineages never "
                "disagree on a rune.",
         verdict="pass", artifact="analysis/lane_278_transcription_diff.py"),
    dict(id="EXP-279-DVM", lane="279",
         question="Is the rune at the disputed position D or M, judged from the page image?",
         method="Page 57 has 12 lines with known rune counts; segment line 1 of its image (58.jpg) into glyphs, note that segments 1 "
                "and 17 are merged pairs, and compare normalised bitmaps: the disputed glyph against the three ᛞ glyphs of the same "
                "line, those three against each other, and two same-rune controls (ᚣ, ᛋ) as the level that identical runes reach "
                "(analysis/lane_279_dvm_rune.py).",
         result="The three ᛞ glyphs agree with each other at 0.98, 0.98 and 1.00, and the controls ᚣ/ᚣ and ᛋ/ᛋ reach 1.00 and 0.982, "
                "so identical runes score at least 0.98. The disputed glyph scores 0.730, 0.744 and 0.744 against the three ᛞ, i.e. "
                "far below that band, and it has many exact twins elsewhere on the page (0.998, 0.998, 0.99, 0.99, 0.982). It is not "
                "a D. The master's M stands and there is no transcription error at that position.",
         verdict="pass", artifact="analysis/lane_279_dvm_rune.py"),
]

CLAIMS = [
    dict(id="K-COR-41", section="corpus", lane="278", epistemic="established",
         text="The per-page transcription is the master from rune 2798 onward, rune for rune: the two in-tree lineages are "
              "identical over all 13136 shared runes, and the per-page file labels are offset by exactly 16 pages (2797 runes).",
         detail="Verified by a full longest-common-subsequence diff, which returns one block and zero substitutions, and by summing "
                "the master's per-page rune counts against every per-page file: 9 of 9 exact. Master pages 1-15 hold 2797 runes, so "
                "relikd_p0-2 is master pages 16-18, relikd_p40-53 is pages 56-69 (3008 runes both sides), and relikd_p56_an_end, the "
                "AN END page, is master page 72, the page whose 85 runes K-COR-34 and K-COR-38 decode. Any future position must say "
                "which numbering it uses; the two differ by 2797 runes.",
         evidence=["analysis/lane_278_transcription_diff.py", "analysis/lane_277_master_gpos.py"],
         exp="EXP-278-TRANSCRIPTION"),
    dict(id="K-COR-42", section="corpus", lane="275", epistemic="established",
         text="The 256-entry code table's skewed first field is not an anomaly: it is exactly the base-60 shadow of 256 bytes. "
              "The payload itself has the same first-field counts, 60 / 58 / 65 / 56 / 17, which is what byte // 60 must give.",
         detail="K-COR-23 tested those counts against a flat 51.2 per class and got chi-square 29.4, p about 6e-6, which made the "
                "table look non-arbitrary and kept K-AUD-06 alive. The right null for a base-60 rendering of 256 bytes is "
                "60 / 60 / 60 / 60 / 16, and against it the observed counts give chi-square 0.81 on 4 df, p = 0.94. Confirmation "
                "from the other side: canon_256.bin's own byte // 60 counts are 60 / 58 / 65 / 56 / 17, identical to the printed "
                "table, and its byte % 60 uses 59 of 60 symbols with exactly f missing, matching what the table shows. So the code "
                "pages are the payload published in the book's own base-60 notation (K-COR-29) and nothing in their distribution "
                "needs explaining. What remains of K-OPEN-07 is the page-16 magic square, and EXP-276-MAGICSQUARE fails to read it "
                "as text in forty readings, while recording that the corpus also carries a second 5x5 grid whose lines all sum to 1033.",
         evidence=["analysis/lane_275_escape_fingerprint.py", "analysis/lane_276_magic_square.py"],
         exp="EXP-276-MAGICSQUARE"),
    dict(id="K-COR-43", section="corpus", lane="279", epistemic="established",
         text="There is no transcription error at the rune K-OPEN-06 flags: at per-page position 9877 (master page 57, line 1, "
              "rune 6) the page image shows M, not D. The M/D pair in the claim is the adjacent M-D at that point.",
         detail="Located only after K-COR-41 fixed the numbering, then settled from the page itself rather than from either "
                "transcription: the three D glyphs of that line agree with each other at 0.98 to 1.00, same-rune controls reach "
                "0.98 to 1.00, and the disputed glyph scores 0.73 against them while having exact twins elsewhere on the page "
                "(0.998). The master's reading stands, the per-page lineage has no error there, and the D-vs-M prior of 5.3:1 for D "
                "was therefore the wrong way round for the wrong reason - the glyph was never in doubt on the page.",
         evidence=["analysis/lane_279_dvm_rune.py"], exp="EXP-279-DVM"),
]


def main():
    for e in EXPS:
        if has(e["id"]):
            print("present", e["id"])
            continue
        subprocess.run(LED + ["experiment", "--id", e["id"], "--lane", e["lane"], "--question", e["question"],
                              "--method", e["method"], "--result", e["result"], "--verdict", e["verdict"],
                              "--artifact", e["artifact"]], check=True)
    for c in CLAIMS:
        if has(c["id"]):
            print("present", c["id"])
            continue
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", c["lane"],
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"],
                     "--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)

    subprocess.run(LED + ["promote", "--id", "K-OPEN-06", "--to", "superseded",
                          "--reason",
                          "Resolved: the position is per-page 9877 = master page 57 line 1 rune 6, and the page image shows M there, "
                          "so no transcription error exists at it (K-COR-43, EXP-279-DVM). The claim is superseded rather than "
                          "established because it asserted an error that the evidence refutes.",
                          "--evidence", "analysis/lane_279_dvm_rune.py"], check=False)
    subprocess.run(LED + ["promote", "--id", "K-COR-23", "--to", "superseded",
                          "--reason",
                          "Its statistical claim used the wrong null. The first field of a base-60 rendering of 256 bytes is "
                          "60/60/60/60/16 by construction, not 51.2 flat; against the correct null the observed 60/58/65/56/17 gives "
                          "chi-square 0.81, p = 0.94, and the payload's own byte//60 counts are identical. See K-COR-42.",
                          "--evidence", "analysis/lane_276_magic_square.py"], check=False)
    subprocess.run(LED + ["attach", "--id", "K-OPEN-07", "--evidence", "analysis/lane_276_magic_square.py"], check=False)
    subprocess.run(LED + ["attach", "--id", "K-COR-30", "--evidence", "analysis/lane_278_transcription_diff.py"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

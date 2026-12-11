"""Record lane 317: the glyph count in the masters, attempted and not calibrating."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-317-GLYPH-WIDTHS", lane="317",
         question="Can the rune count be read out of the page masters as a width distribution - a doubled glyph "
                  "being a blob about twice as wide as its neighbours - and so settle the merge question without a "
                  "classifier?",
         method="For eight unsolved pages: threshold the scan, split into line bands by row ink, take the vertical projection "
                "profile of each band, cut it into blobs and record their widths; a page is judged against its own median "
                "width, and blobs wider than 1.55 medians are counted as doubled "
                "(analysis/lane_317_glyph_widths.py).",
         result="The segmentation does not calibrate, and the numbers say why. On a page with 266 transcribed runes the profile "
                "yields 123 blobs and on two others 3 and 2 blobs with a median width of 490 pixels - the glyphs touch, so whole "
                "phrases become one blob. Where the count is plausible the double-width share is 14-17 % against the 3.4 % a "
                "clean ciphertext would show, which is the same touching-glyph contamination and not a measurement of doubles. "
                "So the clean test K-EXT-08 asks for cannot be done with a projection profile on these scans; it needs "
                "template matching or OCR that reproduces the code pages' known 160 / 208 / 144 glyph counts, which is the "
                "route the map already names.",
         verdict="negative", artifact="analysis/lane_317_glyph_widths.py"),
]

CLAIMS = [
    dict(id="K-COR-63", section="method", lane=317, epistemic="established",
         text="A vertical projection profile cannot count runes in the page masters: the glyphs touch, so a page with 266 "
              "transcribed runes yields 2 to 173 blobs, and the double-width share it reports is that artefact, not a count of "
              "doubled glyphs.",
         detail="Eight unsolved pages, measured against each page's own median glyph width: 2, 3 and 3 blobs on three pages "
                "(median 490 to 837 pixels per blob), 123 to 173 elsewhere, and a wide-blob share of 12.4 % overall against "
                "the 3.4 % a clean ciphertext would give (EXP-317-GLYPH-WIDTHS). This closes the cheapest route to the count "
                "K-EXT-08 wants and leaves the one the map already named: template matching or OCR calibrated to reproduce the "
                "code pages' 160 / 208 / 144 glyph counts.",
         evidence=["analysis/lane_317_glyph_widths.py", "analysis/lane_317_glyph_widths.json"],
         exp="EXP-317-GLYPH-WIDTHS"),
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
        cmd = LED + ["claim", "--id", c["id"], "--section", c["section"], "--lane", str(c["lane"]),
                     "--epistemic", c["epistemic"], "--text", c["text"], "--detail", c["detail"]]
        if c.get("exp"):
            cmd += ["--experiment", c["exp"]]
        for ev in c["evidence"]:
            cmd += ["--evidence", ev]
        subprocess.run(cmd, check=True)
    subprocess.run(LED + ["attach", "--id", "K-EXT-08", "--evidence",
                          "analysis/lane_317_glyph_widths.json"], check=False)
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

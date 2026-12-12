"""Record lane 323: the image files as pad."""
import subprocess
import sys

LED = ["python3", "analysis/map_ledger.py"]


def has(tok):
    return tok in subprocess.run(LED + ["search", tok], capture_output=True, text=True).stdout


EXPS = [
    dict(id="EXP-323-IMAGE-PAD", lane="323",
         question="Is the pad the bytes of the page images themselves - the one source in the artifacts whose monogram is "
                  "flat by construction?",
         method="Bytes of a page image reduced mod 29 as the pad, every offset in the first hundred and fifty thousand, "
                "screened by the piecewise window screen and the best 250 decoded by the repair-aware dynamic program; three "
                "unsolved pages, each against its own image and against the book's first image; judged by adjacency "
                "(analysis/lane_323_image_pad.py).",
         result="Nothing. Six combinations, 150 000 offsets each, and the best score is -3.9141 with no adjacent pair of "
                "dictionary words anywhere. The control is strong: a page enciphered from a known slice of one of those files "
                "comes back with overlap 1.000, and the screen ranks its offset 11th of 150 000, well inside the 250 kept. So "
                "this is a real negative for the offsets scanned on the files named - and only that, since sixty pages times "
                "a megabyte of offsets was not scanned.",
         verdict="negative", artifact="analysis/lane_323_image_pad.py"),
]

CLAIMS = [
    dict(id="K-COR-67", section="cipher mechanism", lane=323, epistemic="bounded",
         text="The image files are not the pad, over the first 150 000 byte offsets of two images against three pages, with "
              "a control that recovers its own slice at rank 11 of 150 000.",
         detail="EXP-323-IMAGE-PAD. The hypothesis was the last untried uniform source: the ciphertext monogram is flat to "
                "0.06 % (K-STAT-15) and K-EX-12 excludes any keystream whose monogram is human-language, while compressed "
                "image bytes are flat almost by construction. Nothing reads: best -3.9141, no adjacent dictionary words, "
                "against a control at overlap 1.000. Bounded in two directions: only two images (the page's own and the "
                "book's first) were used, and only 150 000 offsets of each; a pad taken from a different image, from a later "
                "offset, or from the PDF's own streams is not excluded.",
         evidence=["analysis/lane_323_image_pad.py", "analysis/lane_323_image_pad.json"],
         exp="EXP-323-IMAGE-PAD"),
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
    subprocess.run(LED + ["build"], check=True)
    subprocess.run(["python3", "analysis/hypothesis_register.py"], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

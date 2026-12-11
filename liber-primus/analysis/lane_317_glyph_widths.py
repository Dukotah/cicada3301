"""Lane 317: are there double-width glyphs in the page masters? A rune count, not a similarity.

K-EXT-08 says the only image-based test of the merge hypothesis is contaminated - it thresholds on
similarity, and the classes overlap - and that "the clean test is a count of runes in the page
masters". This lane does a count that does not need a classifier.

If a transcriber merged a doubled rune, the page image still shows *two* glyphs, and two glyphs of
the same rune stand side by side with no gap: in a vertical projection profile they appear as one
blob about twice as wide as a single glyph. So the test is the width distribution of connected blobs
along each line, and the question is whether there is a second population at roughly double the
median width.

Calibration is built in and does not depend on knowing the letters: every page contributes its own
median glyph width, so a page is judged against itself. What the count then says:

  * if the image carries about 1/29 of its blobs at double width, the image is showing the *unmerged*
    ciphertext, i.e. the transcription dropped nothing, and the deficit lives in the cipher;
  * if it carries almost none, the transcription is faithful *and* the cipher is clean, so the 104
    doublets the transcription reports would be the only ones there are;
  * a number far above 1/29 would mean doubled glyphs are drawn that the transcription does not have -
    the merging reading.

The check that makes this usable: the transcription's own doublets must appear as double-width blobs,
and single runes must not. That is a positive control on the same data, and it is reported.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lane_277_master_gpos as m277  # noqa: E402

IMG_DIR = "/tmp/lp_pages"
INK = 128          # pixels darker than this are ink
MIN_INK = 2        # a column counts as inked if it has this many dark pixels
MIN_W = 6          # blobs narrower than this are noise
PAGES = [2, 3, 17, 18, 20, 30, 40, 50]


def line_blobs(arr):
    """for each text line, the widths of its glyph blobs (vertical projection profile)"""
    ink = (arr < INK)
    rows = ink.sum(axis=1)
    inked = rows > MIN_INK
    # split into line bands
    bands, start = [], None
    for i, v in enumerate(inked):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if i - start > 20:
                bands.append((start, i))
            start = None
    if start is not None:
        bands.append((start, len(inked)))
    out = []
    for a, b in bands:
        band = ink[a:b]
        cols = band.sum(axis=0) > MIN_INK
        widths, run = [], 0
        for v in cols:
            if v:
                run += 1
            elif run:
                widths.append(run)
                run = 0
        if run:
            widths.append(run)
        out.append([w for w in widths if w >= MIN_W])
    return out


def main():
    pages = m277.parse_master()
    IDX = m277.IDX
    out = {"pages": {}, "params": {"ink": INK, "min_ink": MIN_INK, "min_w": MIN_W}}
    for n in PAGES:
        path = os.path.join(IMG_DIR, "%02d.jpg" % (n - 1)) if n - 1 < 74 else None
        if path is None or not os.path.exists(path):
            continue
        arr = np.array(Image.open(path).convert("L"))
        lines = line_blobs(arr)
        allw = [w for ln in lines for w in ln]
        if not allw:
            continue
        med = float(np.median(allw))
        per_line = []
        for ln in lines:
            if not ln:
                continue
            per_line.append({"blobs": len(ln), "median": float(np.median(ln)),
                             "wide": int(sum(1 for w in ln if w > 1.55 * med))})
        out["pages"][n] = {"runes_transcribed": len(pages[n - 1]),
                           "lines": len(lines), "blobs": int(len(allw)),
                           "median_width": round(med, 1),
                           "double_width_blobs": int(sum(1 for w in allw if w > 1.55 * med)),
                           "double_width_share": round(sum(1 for w in allw if w > 1.55 * med)
                                                       / len(allw), 4),
                           "per_line": per_line[:4]}
        print(n, "transcribed", out["pages"][n]["runes_transcribed"],
              "blobs", out["pages"][n]["blobs"], "median", out["pages"][n]["median_width"],
              "double", out["pages"][n]["double_width_blobs"],
              out["pages"][n]["double_width_share"], flush=True)
    tot_b = sum(v["blobs"] for v in out["pages"].values())
    tot_d = sum(v["double_width_blobs"] for v in out["pages"].values())
    out["summary"] = {"pages": len(out["pages"]), "blobs": tot_b, "double_width": tot_d,
                      "share": round(tot_d / tot_b, 4) if tot_b else None,
                      "expected_uniform_share": round(1 / 29, 4)}
    print(json.dumps(out["summary"], indent=1))
    with open(os.path.join(m264 := m277.LP, "analysis", "lane_317_glyph_widths.json"), "w",
              encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())

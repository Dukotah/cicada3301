"""Lane 252b - the eleven same-word adjacency hits, rendered for inspection.

Lane 252 defines adjacency by the printed markers instead of a gap threshold and
finds 11 adjacent identical glyph pairs in 934 same-word pairs (1.18 %) against
4 transcribed doublets.  Before that number is used, the hits have to be shown to
be two glyphs and not one glyph in two parts: a split leaves a tiny gap and a
vertical offset, a real doublet leaves a letter gap on one baseline.
"""
import os

from PIL import Image, ImageDraw

from lane_252_marker_pairs import (PAGES, bands, blobs, glyph_vec, group_glyphs,
                                   CACHE, LP)

THR = 150


def main():
    import numpy as np
    hits = []
    for label in PAGES:
        a = np.asarray(Image.open(os.path.join(CACHE, "%02d.jpg" % label)).convert("L"),
                       dtype=np.uint8)
        for li, (y0, y1) in enumerate(bands(a), 1):
            gs = group_glyphs(blobs(a, y0, y1))
            word = []
            words = []
            for g in gs:
                if g["marker"]:
                    if word:
                        words.append(word)
                    word = []
                else:
                    word.append(g)
            if word:
                words.append(word)
            for w in words:
                vs = [glyph_vec(g) for g in w]
                for i in range(len(w) - 1):
                    s = float((vs[i] * vs[i + 1]).sum() / vs[i].size)
                    if s > 0.95:
                        gap = w[i + 1]["x0"] - w[i]["x1"]
                        dtop = abs(w[i]["y0"] - w[i + 1]["y0"])
                        hits.append((label, li, round(s, 3), gap, dtop,
                                     w[i]["x1"] - w[i]["x0"], w[i + 1]["x1"] - w[i + 1]["x0"]))
    print(len(hits), "hits")
    for h in hits:
        print("  page %d line %d sim %.3f gap %d dtop %d widths %d,%d" % h)
    cw, ch = 300, 150
    cols = 2
    rows_n = (len(hits) + cols - 1) // cols
    m = Image.new("L", (cols * cw, rows_n * ch), 255)
    d = ImageDraw.Draw(m)
    for k, (label, li, s, gap, dtop, w1, w2) in enumerate(hits):
        x, y = (k % cols) * cw, (k // cols) * ch
        d.text((x + 6, y + 6), "p%d L%d s%.3f gap%d" % (label, li, s, gap), fill=0)
        im = Image.open(os.path.join(CACHE, "%02d.jpg" % label)).convert("L")
        a = np.asarray(im, dtype=np.uint8)
        bs = bands(a)
        y0, y1 = bs[li - 1]
        crop = im.crop((100, y0 - 10, 2330, y1 + 10))
        crop = crop.resize((int(crop.width * 0.12), int(crop.height * 0.12)), Image.LANCZOS)
        m.paste(crop, (x + 6, y + 34))
    p = os.path.join(LP, "analysis", "pageimg", "hits_11_lines.png")
    m.save(p)
    print("montage", p, m.size)


if __name__ == "__main__":
    main()

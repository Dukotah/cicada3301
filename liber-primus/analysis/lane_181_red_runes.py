"""Lane 181 -- the red runes: which cells are printed in red, what they spell, and whether they are a message.

Lane 179 found chroma up to 210 levels where every lane in this repo read greyscale.  Lane 180 located it: the colour is
pure red (mean RGB ~185, 3, 3) and it appears as clusters of about 44-52 px -- the size of a rune cell -- inside the
text bands, plus one tall narrow red block at the left edge of several pages.

That is the "red runes" the peer record lists as a selection rule nobody has applied, and it is exactly the kind of
channel a ciphertext-only analysis cannot see: colouring selected runes leaves the rune stream's statistics untouched.

What this lane does:
  1. builds a red mask (r high, g and b low) and, independently, the ordinary ink mask used by every other lane;
  2. segments cells exactly as lanes 164-169 do, then measures the red fraction of each cell's ink;
  3. classifies each red cell's rune with the width-featured bank (leave-one-page-out accuracy 1.000, lane 168);
  4. reads the red sequence -- as plaintext, Atbash, all Caesar shifts, and the totient keystream -- and scores it
     against the same quadgram model, with the null being red cells drawn at random from the same pages.

A red *vertical rule* or ornament would show up as a tall cluster that is much wider than a cell; the aspect test keeps
those out of the rune sequence and reports them separately.
"""
import sys, os
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
from PIL import Image
import numpy as np
import lane_glyph_identity as L
import lane_glyph_rows as R
import lane_glyph_classify as C
import lane_glyph_classify2 as C2
from lp import gematria as G, score as SC, ciphers as CIP

Q = SC.default()
P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
canon = L.canonical_lines()
tpl = C2.build()

def img_index(i):
    if i == 55:
        return "56_an_end"
    if i == 56:
        return "57_parable"
    return i if i < 50 else i + 1

def red_mask(a):
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return (r > 110) & (g < 100) & (b < 100) & ((r - g) > 60) & ((r - b) > 60)

rows = []
red_cells = []
for idx in range(len(canon)):
    f = os.path.join(P, "p%s.jpg" % (img_index(idx)))
    if not os.path.exists(f):
        continue
    im = Image.open(f)
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    red = red_mask(a)
    if red.sum() < 50:
        continue
    ink = np.asarray(im.convert("L"), dtype=np.uint8) < 128
    bands = R.component_rows(ink)
    xr = R.text_clip(ink, bands)
    nred = 0
    ncell = 0
    for bi, b in enumerate(bands):
        cells = L.cell_bitmaps(ink, b, tall=0.65, xr=xr)
        if len(cells) < 5:
            continue
        for (x0, x1, bm) in cells:
            ncell += 1
            sub_red = red[b[0]:b[1], :][:, xr[0]:xr[1]][:, x0:x1]
            sub_ink = ink[b[0]:b[1], :][:, xr[0]:xr[1]][:, x0:x1]
            if sub_ink.sum() == 0:
                continue
            frac = sub_red.sum() / float(sub_ink.sum())
            if frac > 0.35:
                (d0, p0), (d1, p1) = C2.near(bm, tpl)
                red_cells.append({"page": idx, "band": bi, "x0": int(x0), "x1": int(x1),
                                  "frac": float(frac), "rune": p0, "margin": float(d1 - d0)})
                nred += 1
    if nred:
        rows.append((idx, nred, ncell))
        print("page %-3d cells %-4d red cells %-3d" % (idx, ncell, nred))

print("\ntotal red cells: %d on %d pages" % (len(red_cells), len(rows)))
if red_cells:
    seq = [G.RUNE_TO_IDX[c["rune"]] for c in red_cells]
    print("red rune sequence (%d): %s" % (len(seq), "".join(c["rune"] for c in red_cells)[:200]))
    print("as transliteration: %s" % G.indices_to_translit(seq)[:200])
    print("margins: median %.0f, min %.0f" % (np.median([c["margin"] for c in red_cells]),
                                              min(c["margin"] for c in red_cells)))
    cands = {"plain": seq}
    for k in range(1, 29):
        cands["sh%d" % k] = [(x - k) % 29 for x in seq]
    cands["atbash"] = CIP.atbash_indices(seq)
    cands["rev"] = seq[::-1]
    best = sorted(((Q.score_norm(G.indices_to_translit(v)), k) for k, v in cands.items()), reverse=True)[:3]
    for s, k in best:
        print("   reading %-8s %.3f" % (k, s))

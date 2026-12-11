"""Lane 179 -- does the book carry colour, and did our pipeline throw it away?

Every lane in this repo reads the page masters through `Image.convert("L")`.  That is the right choice for a book set
in black on white, and it silently discards anything that is not: a coloured mark, a tinted rune, a red heading.  The
peer record's blind-spot list even names "the red runes" as a selection rule that nobody has applied, and the 27x27
claim repository ships a document titled `04-red-heading.md`.

So the question is cheap and it is ours to answer: is there chroma in the page masters at all?  A conversion to
greyscale cannot invent it, so if the masters are grey, the channel does not exist and no future lane needs to look; if
they are not, every reading in this repo is colour-blind and that is worth knowing before another negative.

Measured per page: the fraction of pixels whose chroma (max channel minus min channel) exceeds 30 and 60 levels, where
that ink sits, and whether the file carries an ICC profile or is a greyscale JPEG to begin with.
"""
import sys, glob, os
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
from PIL import Image
import numpy as np

P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
files = sorted(glob.glob(P + "/p*.jpg"))
print("images: %d" % len(files))
rows = []
for f in files:
    try:
        im = Image.open(f)
    except Exception:
        continue
    icc = "icc" if "icc_profile" in im.info else "-"
    mode = im.mode
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    chroma = a.max(axis=2) - a.min(axis=2)
    n = chroma.size
    c30 = int((chroma > 30).sum())
    c60 = int((chroma > 60).sum())
    rows.append((os.path.basename(f), mode, icc, n, c30, c60,
                 c30 * 100.0 / n, c60 * 100.0 / n,
                 int(chroma.max()), float(chroma.mean())))
print("%-12s %-4s %-4s %10s %8s %8s %7s %7s %5s %6s" %
      ("file", "mode", "icc", "pixels", ">30", ">60", "%>30", "%>60", "max", "mean"))
worst = sorted(rows, key=lambda r: -r[6])[:12]
for r in worst:
    print("%-12s %-4s %-4s %10d %8d %8d %7.3f %7.3f %5d %6.2f" % r)
tot30 = sum(r[4] for r in rows)
totpx = sum(r[3] for r in rows)
print("\nTOTAL: %d of %d pixels carry chroma > 30 (%.4f %%), %d carry > 60 (%.5f %%)"
      % (tot30, totpx, 100.0 * tot30 / totpx, sum(r[5] for r in rows), 100.0 * sum(r[5] for r in rows) / totpx))
n_icc = sum(1 for r in rows if r[2] == "icc")
print("pages carrying an ICC profile: %d of %d" % (n_icc, len(rows)))

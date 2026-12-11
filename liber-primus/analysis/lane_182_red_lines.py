"""Lane 182 -- the red channel read per LINE: which printed lines are red, and does the pattern carry anything.

Attribution first, because a channel that belongs to a transcriber is not a channel.  Our page masters turn out to be
the **original onion-7 release** files: `original-onion7/27.jpg` carries 89 256 red pixels, exactly the count our p27
carries, while the processed `pages/` copy of the same page has none (max chroma 5) -- krisyotam's `pages/` numbering is
offset by 17.  So the red is in the files Cicada published, and every lane in this repo destroyed it by reading through
`Image.convert("L")`.

Geometry (lane 180/181): the red is not a solid block (bbox fill 0.07-0.16), it spans the full text width, and it runs
in units of one text band (113 px) or a few consecutive bands.  So the unit of selection is the **line**, not the rune:
whole printed lines are red.

That makes the channel small and exactly of the kind a ciphertext-only analysis cannot see: which of the book's ~640
printed lines are red.  If the author coloured lines to encode, the sequence of red/black over the reading order is the
message; if the red is aesthetic (headings, stanza markers), the pattern will show that instead.

This lane measures the per-line red fraction for every page, reports the pattern, and tests the obvious encodings:
run lengths, and the bit string of red/black grouped at 5, 6 and 7 bits per character.
"""
import sys, os
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/src")
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
from PIL import Image
import numpy as np
import lane_glyph_identity as L
import lane_glyph_rows as R

P = "/mnt/c/Users/Admin/AppData/Local/Temp/rel"
canon = L.canonical_lines()

def img_index(i):
    if i == 55:
        return "56_an_end"
    if i == 56:
        return "57_parable"
    return i if i < 50 else i + 1

def red_mask(a):
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    return (r > 110) & (g < 100) & (b < 100) & ((r - g) > 60) & ((r - b) > 60)

pattern = []          # (page, band index, red fraction, n_ink)
for idx in range(len(canon)):
    f = os.path.join(P, "p%s.jpg" % (img_index(idx)))
    if not os.path.exists(f):
        continue
    im = Image.open(f)
    if im.mode == "L":
        continue
    a = np.asarray(im.convert("RGB"), dtype=np.int16)
    red = red_mask(a)
    ink = np.asarray(im.convert("L"), dtype=np.uint8) < 128
    bands = R.component_rows(ink)
    xr = R.text_clip(ink, bands)
    for bi, b in enumerate(bands):
        sub_red = red[b[0]:b[1], xr[0]:xr[1]]
        sub_ink = ink[b[0]:b[1], xr[0]:xr[1]]
        n = int(sub_ink.sum())
        if n < 200:
            continue
        pattern.append((idx, bi, float(sub_red.sum()) / n, n))

print("band records: %d over %d colour pages" % (len(pattern), len({p[0] for p in pattern})))
reds = [p for p in pattern if p[2] > 0.5]
mixed = [p for p in pattern if 0.05 < p[2] <= 0.5]
black = [p for p in pattern if p[2] <= 0.05]
print("lines: %d red (>50%% of ink), %d mixed (5-50%%), %d black (<=5%%)" % (len(reds), len(mixed), len(black)))
print("\nfraction distribution (percentiles): %s" %
      [round(float(np.percentile([p[2] for p in pattern], q)), 3) for q in (5, 25, 50, 75, 90, 95, 99)])

print("\nper page red-line pattern (R = red, m = mixed, . = black), in reading order:")
by_page = {}
for (idx, bi, fr, n) in pattern:
    by_page.setdefault(idx, []).append((bi, fr))
for idx in sorted(by_page):
    s = "".join("R" if fr > 0.5 else ("m" if fr > 0.05 else ".") for _bi, fr in sorted(by_page[idx]))
    print("  page %-3d %-14s  (%d lines, %d red)" % (idx, s, len(s), s.count("R")))

# the bit string over all measured lines, in page+band order
bits = "".join("1" if fr > 0.5 else "0" for (_i, _b, fr, _n) in pattern)
print("\nbit string (%d lines), first 160: %s" % (len(bits), bits[:160]))
print("runs: %s" % ", ".join("%d%s" % (len(list(g)), k) for k, g in __import__("itertools").groupby(bits)))
for w in (5, 6, 7):
    chars = []
    for i in range(0, len(bits) - w + 1, w):
        v = int(bits[i:i + w], 2)
        chars.append(chr(v + 65) if v < 26 else (" " if v == 26 else ("." if v == 27 else "?")))
    print("%d-bit groups -> %s" % (w, "".join(chars)[:80]))
print("\nmixed lines (5-50%%) are where the measurement is ambiguous: %s"
      % ", ".join("p%d/b%d %.2f" % (p[0], p[1], p[2]) for p in mixed[:10]))

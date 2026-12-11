import sys
sys.path.insert(0, "/mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis")
import numpy as np
from PIL import Image
import lane_glyph_identity as L
import lane_glyph_rows as R
from probe_tall import page_lines
canon = L.canonical_lines()
for idx in (27, 33, 39, 40, 26, 32, 36, 38, 37):
    g = [len(c) for c in page_lines(idx, 0.65)]
    c = [len(l) for l in canon[idx]]
    n = min(len(g), len(c))
    diffs = [g[i]-c[i] for i in range(n)]
    print("p%-3d lines got=%d canon=%d  tot %+d | per-line %s"
          % (idx, len(g), len(c), sum(g)-sum(c), diffs))

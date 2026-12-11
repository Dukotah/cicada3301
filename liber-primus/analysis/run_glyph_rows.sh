#!/bin/bash
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
python3 lane_glyph_rows.py > glyph_rows.log 2>&1
echo "rc=$?" >> glyph_rows.log

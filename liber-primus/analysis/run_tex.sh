#!/bin/bash
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
exec python3 -u lane_gpu_twooffset.py sweep tex 1293840000 1483228800 --ckpt tex_vdelete_era.json >> tex_vdelete_era.log 2>&1

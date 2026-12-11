#!/bin/bash
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
python3 bench_prefix.py 8192 4096 > bench_prefix.log 2>&1
echo "rc=$?" >> bench_prefix.log

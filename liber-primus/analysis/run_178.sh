#!/bin/bash
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
python3 -u lane_178_runningkey_full.py > rk178.log 2>&1
echo "EXIT $?" >> rk178.log

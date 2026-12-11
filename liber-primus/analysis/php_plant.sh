#!/bin/bash
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
python3 lane_gpu_drift_kernel.py php plant 0 1024 > php_plant0.log 2>&1
echo "rc=$?" >> php_plant0.log

#!/bin/bash
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
# PHP 5.x mt_rand(0,28) == red 1, over the plausible authoring window 2013-01-01 .. 2015-01-01
python3 lane_gpu_drift_kernel.py php 1356998400 1420070400 1 \
    --chunk 16384 --ckpt php_era5x.json > php_era5x.log 2>&1
echo "rc=$?" >> php_era5x.log

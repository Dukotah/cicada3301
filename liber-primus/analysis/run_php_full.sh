#!/bin/bash
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
exec python3 -u lane_driver.py --specs lane_specs_php_full.json --chunk 8192 --prefix 1500 --prebar 5 \
    --flush 512 --flushmin 4 --flushchunks 64 >> lane_driver_php_full.log 2>&1

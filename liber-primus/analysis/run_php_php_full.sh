#!/bin/bash
# MT_RAND_PHP (pre-7.1 twist) full 32-bit sweep, six lanes, resumable via per-lane ckpt.
# Gate before launch (lane 188): PhpMT twin bit-exact vs real PHP 8.5.4 (5 seeds x 2000
# draws x 2 modes, 0 mismatches); CUDA phpgenphp vs that twin max|delta| = 0 on three
# reductions; planted end-to-end RECOVERED at both red 0 and red 2.
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
exec python3 -u lane_driver.py --specs lane_specs_php_php.json --chunk 8192 --prefix 1500 --prebar 5 \
    --flush 512 --flushmin 4 --flushchunks 64 >> lane_driver_php_php.log 2>&1

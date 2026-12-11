#!/bin/bash
# Resume every era lane from its checkpoint under one process, with prefix screening.
# Screening floor: bar * sd_full * sqrt(n/P) nats.  With P=1500 and bar=5 that is ~0.33 nats of per-rune
# advantage -- a true key shows ~2.3, so the floor sits far below anything the scorer could call a key.
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
exec python3 -u lane_driver.py --specs lane_specs.json --chunk 8192 --prefix 1500 --prebar 5 --flush 512 \
    >> lane_driver.log 2>&1

#!/usr/bin/env bash
# Read the corpus at seventeen, then at eighteen, on the batched climb (lane 533).  Resumable per block.
set -u
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus || exit 1
echo "seventeen starting $(date -u +%FT%TZ)" >> analysis/lane_534_corpus17.log
python3 -u analysis/lane_534_corpus_batch.py pages 17 1024 >> analysis/lane_534_corpus17.log 2>&1
echo "seventeen finished $(date -u +%FT%TZ)" >> analysis/lane_534_corpus17.log
echo "eighteen starting $(date -u +%FT%TZ)" >> analysis/lane_534_corpus18.log
python3 -u analysis/lane_534_corpus_batch.py pages 18 1024 >> analysis/lane_534_corpus18.log 2>&1
echo "eighteen finished $(date -u +%FT%TZ)" >> analysis/lane_534_corpus18.log

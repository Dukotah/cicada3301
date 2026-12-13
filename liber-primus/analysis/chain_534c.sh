#!/usr/bin/env bash
# The length-matched noise ceiling for the reads in flight: the same search on shuffles, at 16, 17 and 18.
set -u
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus || exit 1
for L in 16 17 18; do
  echo "ceiling L=$L starting $(date -u +%FT%TZ)" >> analysis/lane_534_ceiling.log
  LP_CORPUS_PATH=analysis/lane_534_ceiling.json python3 -u analysis/lane_534_corpus_batch.py ladder 65 $L 1024 >> analysis/lane_534_ceiling.log 2>&1
  LP_CORPUS_PATH=analysis/lane_534_ceiling.json python3 -u analysis/lane_534_corpus_batch.py ladder 48 $L 1024 >> analysis/lane_534_ceiling.log 2>&1
done
echo "ceiling done $(date -u +%FT%TZ)" >> analysis/lane_534_ceiling.log

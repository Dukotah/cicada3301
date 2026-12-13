#!/usr/bin/env bash
# The L15 over-bar block's searched null, then the sixteen-rune corpus read on the batched climb.
set -u
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus || exit 1
echo "nulls starting $(date -u +%FT%TZ)" >> analysis/lane_534_corpus16.log
LP_CORPUS_PATH=analysis/lane_503_corpus.json python3 -u analysis/lane_534_corpus_batch.py nulls 15 1024 65,72 >> analysis/lane_534_corpus16.log 2>&1
echo "nulls finished, sixteen starting $(date -u +%FT%TZ)" >> analysis/lane_534_corpus16.log
LP_CORPUS_PATH=analysis/lane_503_corpus16.json python3 -u analysis/lane_534_corpus_batch.py pages 16 1024 >> analysis/lane_534_corpus16.log 2>&1
echo "sixteen finished $(date -u +%FT%TZ)" >> analysis/lane_534_corpus16.log

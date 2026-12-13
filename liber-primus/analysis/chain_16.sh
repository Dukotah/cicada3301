#!/usr/bin/env bash
# Run the corpus read at sixteen as soon as the fifteen run is done.
#
# Why sixteen: K-INST-156 measured that no key-independent statistic has power against a repair ciphertext past about
# period 15 - coincidence-at-lag reads 0.7-2.0 z at period 20 where the null band is 3.03 +- 0.45 - so the short-period
# closures (K-COR-69 to 300, the external toolkit's kappa to 300) do not reach here.  What is left is exact search, and
# K-INST-125 measured the cheap search's reach at seventeen (hit 1.00, 432 s on a plant), so sixteen is inside reach and
# has never been read on the corpus.
#
# Resumable: lane_503_corpus.py checkpoints per block and skips any tag already present, so a killed run resumes.
set -u
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus || exit 1
while pgrep -f "lane_503_corpus.py 15" > /dev/null; do sleep 60; done
echo "sixteen run starting $(date -u +%FT%TZ)" >> analysis/lane_503_corpus16.log
python3 -u analysis/lane_503_corpus.py 16 1024 >> analysis/lane_503_corpus16.log 2>&1
echo "sixteen run finished $(date -u +%FT%TZ)" >> analysis/lane_503_corpus16.log

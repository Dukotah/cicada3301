#!/usr/bin/env bash
# Run the remaining lane 503 work in order, without competing with itself:
#   wait for the 12/14 corpus pass, then its shuffle nulls, then the corpus at fifteen.
set -u
cd "$(dirname "$0")/.." || exit 1

while pgrep -f 'lane_503_corpus.py 12,14' >/dev/null 2>&1; do sleep 60; done

python3 -u analysis/lane_503_corpus.py nulls 12 256 >> analysis/lane_503_nulls.log 2>&1
python3 -u analysis/lane_503_corpus.py nulls 14 256 >> analysis/lane_503_nulls.log 2>&1
python3 -u analysis/lane_503_corpus.py 15 1024 > analysis/lane_503_corpus15.log 2>&1
echo "chain 503 done" >> analysis/lane_503_chain.log

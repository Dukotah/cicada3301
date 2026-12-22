#!/bin/bash
cd "$(dirname "$0")"
export NUMBA_NUM_THREADS=2
for f in F1 F2 F3 F1la; do python -X utf8 adj.py real $f; done
echo REAL-DONE

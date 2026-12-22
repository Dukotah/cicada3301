#!/bin/bash
# R51-D1 part-2 pipeline (resumable). Waits for the power study, then calib -> pc -> null -> bar -> real.
cd "$(dirname "$0")"
export NUMBA_NUM_THREADS=2
while ! grep -q "^done" power_60_240.log 2>/dev/null; do sleep 20; done
[ -f calib.json ] || python -X utf8 adj.py calib
[ -f pipeline_pc.json ] || python -X utf8 adj.py pc
python -X utf8 adj.py null
[ -f BAR.json ] || python -X utf8 adj.py bar
for f in F1 F2 F3 F1la; do python -X utf8 adj.py real $f; done
echo PIPELINE-DONE

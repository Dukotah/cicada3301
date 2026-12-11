#!/bin/bash
cd /mnt/c/Users/Admin/.vibe/scratch/be5a1e5c-82de-4162-b54e-4323cdf2c74a/repo/liber-primus/analysis
python3 lane_resync_plant.py 30 3100 2>&1 | grep -E "plant:|truth scores|verdict"
echo
python3 lane_resync_plant.py 8 8000 2>&1 | grep -E "plant:|truth scores|verdict"
echo
python3 lane_resync_plant.py 30 8000 2>&1 | grep -E "plant:|truth scores|verdict"

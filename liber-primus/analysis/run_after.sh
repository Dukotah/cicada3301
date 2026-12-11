#!/usr/bin/env bash
# Wait for a pid to exit, then run a command -- so a queued sweep starts without babysitting.
# Usage: bash run_after.sh <pid> <command...>
pid="$1"; shift
while kill -0 "$pid" 2>/dev/null; do sleep 20; done
echo "[run_after] pid $pid gone at $(date -u +%H:%M:%S); starting: $*"
exec "$@"

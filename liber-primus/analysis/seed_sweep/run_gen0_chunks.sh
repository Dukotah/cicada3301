#!/usr/bin/env bash
# gen=0 (glibc random()%29) full 32-bit sweep, in resumable chunks.
# The original run_full32.sh put gen=0 first and it never wrote a line, so the
# highest-prior clock-free generator had no coverage at all. Chunked so a kill
# costs at most one chunk, and completed chunks are skipped on relaunch.
cd "$(dirname "$0")"
OUT=results_gen0_full32.txt
BAR=-12.0602          # FWER 0.01 bar on the full 32-bit space (corrected from -12.5)
CHUNK=$((1<<28))
TOTAL=$((1<<32))
export OMP_NUM_THREADS=12
for ((lo=0; lo<TOTAL; lo+=CHUNK)); do
  hi=$((lo+CHUNK)); [ $hi -gt $TOTAL ] && hi=$TOTAL
  if grep -q "seeds=$lo\.\.$hi" "$OUT" 2>/dev/null; then continue; fi
  echo "START $lo..$hi $(date -u +%H:%M:%S)" >> "$OUT"
  ./sweep 0 $lo $hi 48 $BAR >> "$OUT" 2>&1
done
echo "GEN0 DONE $(date -u +%FT%TZ)" >> "$OUT"

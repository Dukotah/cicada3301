#!/bin/bash
# R51-S1 driver. ./queue.sh Q1|Q2   (1 thread each; resumable per chunk: a chunk file with a SUMMARY line is skipped)
cd "$(dirname "$0")"
T0=1325376000; T1=1391212800
job() { local f=out/$1.txt; grep -q "^SUMMARY" "$f" 2>/dev/null && return; [ -f "$f.tmp" ] && return
  echo "$(date +%T) start $1" >> progress.log; shift; "$@" > "$f.tmp" && mv "$f.tmp" "$f"
  echo "$(date +%T) done  $(basename $f) $(grep -c '^PASS' $f) passes" >> progress.log
  if grep -q '^PASS' "$f"; then  # crosser screen (sh2: z>=10; sg: stage-1 pass -> needs 1024-word recheck)
    awk '/^PASS/ && /z=/ { split($NF,a,"="); if (a[2]+0 >= 10) print "CROSSER-CANDIDATE", FILENAME, $0 }' "$f" >> progress.log
    grep '^PASS' "$f" | grep -v 'z=' | sed "s|^|SG-STAGE1 $f |" >> progress.log
  fi; }
rng() { local pre=$1 lo=$2 hi=$3 C=$4; shift 4      # remaining args: command with @LO @HI
  while [ $lo -lt $hi ]; do local h=$((lo+C)); [ $h -gt $hi ] && h=$hi
    local a=("$@"); a=("${a[@]//@LO/$lo}"); a=("${a[@]//@HI/$h}")
    job ${pre}_${lo} "${a[@]}"; lo=$h; done; }
SA1=$((1<<20)); D0=20120101; D1=20141232; S25=$((1<<25))
# queue4: started after Q1 finished (spare core). interleave mode 1 on SMALL-A, then leftover unshuffle cells.
for g in py27 php5 d48 glibc mtg53; do
  rng sgM1A_$g 0 $SA1 1048576 ./sg $g @LO @HI lens_join.txt 1 4 0 1
  rng sgM1D_$g $D0 $D1 1100000 ./sg $g @LO @HI lens_join.txt 1 4 0 1
done
for g in glibc d48 np; do
  rng shA_$g 0 $SA1 262144 ./sh2 multi $g @LO @HI cfg_real.txt 7 1
  rng shD_$g $D0 $D1 1100000 ./sh2 multi $g @LO @HI cfg_real.txt 7 1
done
for g in d48 glibc py27; do rng shB_$g $SA1 $S25 2097152 ./sh2 multi $g @LO @HI cfg_whole.txt 7 1; done
echo "$(date +%T) Q4 ALL DONE" >> progress.log

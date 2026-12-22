#!/bin/bash
# R51-S1 driver. ./queue.sh Q1|Q2   (1 thread each; resumable per chunk: a chunk file with a SUMMARY line is skipped)
cd "$(dirname "$0")"
T0=1325376000; T1=1391212800
job() { local f=out/$1.txt; grep -q '^SUMMARY' "$f" 2>/dev/null && return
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
if [ "$1" = Q1 ]; then
  [ -f plant_s1.done ] || { python3 plant_s1.py sh > plant_sh.log 2>&1 && touch plant_s1.done; }
  rng iid_d48   $T0 $T1 5000000 ./sg d48 @LO @HI lens_join.txt 0 16 1 1
  rng iid_glibc $T0 $T1 5000000 ./sg glibc @LO @HI lens_join.txt 0 16 1 1
  rng iid_php5  1335376000 $T1 5000000 ./sg php5 @LO @HI lens_join.txt 0 16 1 1
  rng iid_bash42 $T0 $T1 5000000 ./sg bash42 @LO @HI lens_join.txt 0 16 1 1
  rng iid_bash50 $T0 $T1 5000000 ./sg bash50 @LO @HI lens_join.txt 0 16 1 1
fi
if [ "$1" = Q2 ]; then
  for g in py27 py3 np d48 glibc; do
    rng shA_$g 0 $SA1 262144 ./sh2 multi $g @LO @HI cfg_real.txt 7 1
    rng shD_$g $D0 $D1 1100000 ./sh2 multi $g @LO @HI cfg_real.txt 7 1
  done
  for g in py27 php5 d48 glibc mtg53 mt32 bash42 bash50 msvc; do
    rng sgA_$g 0 $SA1 1048576 ./sg $g @LO @HI lens_join.txt 0 16 1 1
    rng sgD_$g $D0 $D1 1100000 ./sg $g @LO @HI lens_join.txt 0 16 1 1
  done
  for g in py27 d48 glibc py3 np; do rng shB_$g $SA1 $S25 2097152 ./sh2 multi $g @LO @HI cfg_whole.txt 7 1; done
  for g in py27 php5 d48 glibc; do rng sgB_$g $SA1 $S25 4194304 ./sg $g @LO @HI lens_join.txt 0 16 1 1; done
  for g in py3 np; do rng shT_$g $T0 $T1 2000000 ./sh2 multi $g @LO @HI cfg_real.txt 7 1; done
fi
echo "$(date +%T) $1 ALL DONE" >> progress.log

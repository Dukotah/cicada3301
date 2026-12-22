#!/bin/bash
# R50-L1 driver v2 (after Addendum A): unshuffle first, then the i.i.d.-draw sweeps. Resumable per chunk.
cd "$(dirname "$0")"
T0=1325376000; T1=1391212800; C=10000000; MU=0.008555094369545529; SD=0.0017387190169980051
job() { local f=out/$1.txt; grep -q '^SUMMARY' "$f" 2>/dev/null && return
  echo "$(date +%T) start $1" >> progress.log; shift; "$@" > "$f.tmp" && mv "$f.tmp" "$f"
  echo "$(date +%T) done  $(basename $f) $(grep -c '^PASS' $f) passes" >> progress.log; }
chunks() { local pre=$1 lo=$2 hi=$3; shift 3
  while [ $lo -lt $hi ]; do local h=$((lo+C)); [ $h -gt $hi ] && h=$hi
    job ${pre}_${lo} "${@//@LO/$lo}"; lo=$h; done; }
run_sh() { local pre=$1 g=$2; local lo=$T0
  while [ $lo -lt $T1 ]; do local h=$((lo+C)); [ $h -gt $T1 ] && h=$T1
    job ${pre}_${lo} ./sh $g $lo $h lp2_lengths.txt $MU $SD 7 2; lo=$h; done; }
run_sg() { local pre=$1 g=$2 mode=$3 oi=$4 ob=$5; local lo=$T0
  while [ $lo -lt $T1 ]; do local h=$((lo+C)); [ $h -gt $T1 ] && h=$T1
    job ${pre}_${lo} ./sg $g $lo $h lp2_lengths.txt $mode $oi $ob 2; lo=$h; done; }
run_sh shuf_py27 py27
run_sg time_py27 py27 0 16 1
run_sh shuf_d48 d48
run_sh shuf_glibc glibc
run_sg time_php5 php5 0 16 1
run_sg time_d48 d48 0 16 1
run_sg time_glibc glibc 0 16 1
run_sg timeM1_py27 py27 1 4 0
run_sg time_mtg53 mtg53 0 16 1
run_sg time_mt32 mt32 0 16 1
run_sg timeI_bash42 bash42 0 16 0
run_sg timeI_bash50 bash50 0 16 0
run_sg timeI_msvc msvc 0 16 0
echo "$(date +%T) ALL DONE" >> progress.log

#!/bin/bash
# R50-L1 sweep driver. Resumable: a job whose out/<name>.txt already holds a SUMMARY line is skipped.
# Each job: ./sg gen lo hi lenfile mode OI OB 2   (2 threads)
cd "$(dirname "$0")"
T0=1325376000; T1=1391212800; S1=33554432; C=10000000
job() { # name gen lo hi file mode OI OB
  local f=out/$1.txt
  grep -q '^SUMMARY' "$f" 2>/dev/null && return
  echo "$(date +%T) start $1" >> progress.log
  ./sg $2 $3 $4 $5 $6 $7 $8 2 > "$f.tmp" && mv "$f.tmp" "$f"
  echo "$(date +%T) done  $1 $(grep -c '^PASS' $f) passes" >> progress.log
}
chunks() { # prefix gen lo hi file mode OI OB
  local lo=$3
  while [ $lo -lt $4 ]; do local hi=$((lo+C)); [ $hi -gt $4 ] && hi=$4
    job ${1}_${lo} $2 $lo $hi $5 $6 $7 $8; lo=$hi; done
}
# P0 explicit null: shuffled LP2 lengths, 1e6 seeds per generator
for g in py27 php5 d48 glibc mtg53 mt32 bash42 bash50 msvc; do job null_$g $g 1000000 2000000 shuf_lengths.txt 0 16 1; done
# P1 TIME, interval (o=0..15) + bins (o=0)
for g in py27 php5 d48 glibc mtg53 mt32; do chunks time_$g $g $T0 $T1 lp2_lengths.txt 0 16 1; done
# P2 TIME interval-only for 15-bit gens; mode-1 interleave for py27/php5
for g in bash42 bash50 msvc; do chunks timeI_$g $g $T0 $T1 lp2_lengths.txt 0 16 0; done
for g in py27 php5; do chunks timeM1_$g $g $T0 $T1 lp2_lengths.txt 1 4 0; done
# P3 SMALL [0,2^25)
for g in py27 php5 d48 glibc mtg53 mt32; do chunks small_$g $g 0 $S1 lp2_lengths.txt 0 16 1; done
for g in bash42 bash50 msvc; do chunks smallI_$g $g 0 $S1 lp2_lengths.txt 0 16 0; done
# P4 TIME bins for 15-bit gens
for g in bash42 bash50 msvc; do chunks timeB_$g $g $T0 $T1 lp2_lengths.txt 0 0 1; done
echo "$(date +%T) ALL DONE" >> progress.log

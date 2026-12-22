#!/bin/bash
cd "$(dirname "$0")"
gcc -O3 -march=native -fopenmp -Wall -o sh2 sh2.c -lm || exit 1
for g in py27 py3 np glibc d48; do /usr/bin/time -f "%es $g" ./sh2 multi $g 1332850000 1332900000 cfg_real.txt 7 2 | grep -E "PASS|SUMMARY|J_whole" | cut -c1-110; done

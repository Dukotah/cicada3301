#!/bin/bash
cd "$(dirname "$0")"
gcc -O3 -march=native -fopenmp -Wall -o sg sg.c && gcc -O2 -o refgen refgen.c && echo built

#!/bin/bash
# R49-T1 job chain (run after the first null/numeric/words chain finishes).
cd "$(dirname "$0")"
python confirm.py sweep_null.json > confirm_null.log 2>&1
python confirm.py sweep_numeric.json > confirm_numeric.log 2>&1
python confirm.py sweep_words.json > confirm_words.log 2>&1
python hashphrase.py > hashphrase.log 2>&1
for v in "1 1" "2 0" "2 1"; do
  set -- $v
  python run_sweep.py numeric $1 $2 > numeric_a$1i$2.log 2>&1
  python run_sweep.py words $1 $2 > words_a$1i$2.log 2>&1
done
python run_sweep.py null 2 1 > null_a2i1.log 2>&1
python confirm.py sweep_numeric_a1i1.json sweep_numeric_a2i0.json sweep_numeric_a2i1.json > confirm_numvar.log 2>&1
python confirm.py sweep_words_a1i1.json sweep_words_a2i0.json sweep_words_a2i1.json > confirm_wordvar.log 2>&1
python confirm.py sweep_null_a2i1.json > confirm_nullvar.log 2>&1
for abi in LP64 ILP32; do for s in -1 1; do for a in 1 2; do
  python bash_of.py sweep $abi $s $a > bash_${abi}_s${s}_a${a}.log 2>&1
done; done; done
python run_texts.py > texts.log 2>&1
echo PIPELINE DONE > pipeline.done

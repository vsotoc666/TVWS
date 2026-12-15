#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema
python det9.py 400 0 4.17 > logs9/det_vs1.txt 2>&1 &
for d in 3 -6 6.4; do python det9.py 400 $d 1 > logs9/det_vs2_$d.txt 2>&1 & done
wait; echo FIN > logs9/FIN_DET

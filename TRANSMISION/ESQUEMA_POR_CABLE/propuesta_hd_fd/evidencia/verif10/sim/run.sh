#!/bin/bash
source ~/envs/SDR/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=/home/victors/Desktop/VRI/TVWS:/tmp/claude-1000/s/890697729072/scratchpad/esquema
cd /tmp/claude-1000/s/890697729072/scratchpad/verif10/sim; mkdir -p logs
cat jobs.txt | xargs -P 14 -d '\n' -I{} bash -c 'j="{}"; IFS="|" read -r OUT ARGS <<< "$j"; python h10.py $ARGS > logs/$OUT.txt 2>&1'
echo FIN > logs/FIN

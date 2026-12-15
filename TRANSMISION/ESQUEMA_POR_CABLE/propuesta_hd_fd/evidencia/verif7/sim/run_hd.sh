#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif7/sim
for l in gw cli; do for s in -10 -24; do for k in 0 1; do echo "$l $s $k"; done; done; done | xargs -P 8 -L1 bash -c 'python hdfase.py $0 $1 $2 4 > logs/hdfase_$0_$1_$2.txt 2>&1'
echo FIN > logs/FIN_HD

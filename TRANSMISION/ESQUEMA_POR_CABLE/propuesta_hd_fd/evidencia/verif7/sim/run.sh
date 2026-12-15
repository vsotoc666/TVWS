#!/bin/bash
source ~/envs/SDR/bin/activate
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif7/sim
# sirhi y ctl largos primero
sort -r -t' ' -k1,1 jobs.txt | xargs -P 18 -I{} bash -c "python {}" 2> logs/xargs_err.log
echo FIN > logs/FIN

#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif7/canal
python sim_canal_v7.py 40 0 77 > canal_rv0_s77.txt 2>&1 &
python sim_canal_v7.py 40 8 78 > canal_rv8_s78.txt 2>&1 &
wait

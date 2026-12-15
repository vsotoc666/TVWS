#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema
for d in 1 2 3; do for dl in -1 0 1; do VS2_D=$d VS2_DELTA=$dl DMAX_FD=4 python vida_v9.py --regla7 > logs9/vida_d${d}_dl${dl}.txt 2>&1 & done; done
VS2_D=0 VS2_DELTA=0 DMAX_FD=4 python vida_v9.py --regla7 > logs9/vida_sinvs2.txt 2>&1 &
VS2_D=0 VS2_DELTA=0 DMAX_FD=4 python vida_v9.py --regla7 --doble > logs9/vida_sinvs2_doble.txt 2>&1 &
wait; echo FIN > logs9/FIN_VIDA

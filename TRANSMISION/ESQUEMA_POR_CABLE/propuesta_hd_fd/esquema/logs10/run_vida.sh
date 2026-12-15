#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1 DMAX_FD=4 NP=18
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema
for g in 0 4 8 12 14 16 19; do FAM=dos D=2 G=$g python vida_v10.py --regla7 > logs10/vida_dos_g$g.txt 2>&1; done
FAM=una D=2 python vida_v10.py --regla7 > logs10/vida_una_d2.txt 2>&1
for d in 4 8 16; do MODO=hd FAM=una D=$d python vida_v10.py --regla7 > logs10/vida_hd_d$d.txt 2>&1; done
echo FIN > logs10/FIN_VIDA

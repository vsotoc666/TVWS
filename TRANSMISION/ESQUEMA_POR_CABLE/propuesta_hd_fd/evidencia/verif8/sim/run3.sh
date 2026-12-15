#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif8/sim
while ! grep -q DONE ../suite/resumen.txt 2>/dev/null; do sleep 10; done
for l in gw cli; do for s in -27 -24; do python hueco8.py $l hd $s dc 30 60 0.12 0.13 3.0 19 20 > ../logs/hdN_${l}_${s}_dc.txt 2>&1; done; done
echo FIN > ../logs/FIN_SIM3

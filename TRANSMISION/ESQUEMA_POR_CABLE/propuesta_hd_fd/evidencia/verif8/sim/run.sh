#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif8/sim
while IFS='|' read -r args name; do python hueco8.py $args > ../logs/$name.txt 2>&1; done < jobs.txt
# DC estatico RX -20 dB
for l in gw cli; do DCRX=-20 python hueco8.py $l largo -27 dc 15 > ../logs/dcrx20_${l}_-27.txt 2>&1; DCRX=-10 python hueco8.py $l largo -27 dc 15 > ../logs/dcrx10_${l}_-27.txt 2>&1; done
echo FIN > ../logs/FIN_SIM

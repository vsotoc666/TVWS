#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif8/sim
while [ ! -f ../logs/FIN_SIM ]; do sleep 5; done
for l in gw cli; do for s in -24 -27; do python arranque8.py $l $s dc 20 30 > ../logs/arranque_${l}_${s}_dc.txt 2>&1; done
python arranque8.py $l -27 hold 10 30 > ../logs/arranque_${l}_-27_hold.txt 2>&1; done
# sensibilidad k_dc con SI CFO 30 Hz (Cliente)
python hueco8.py cli largo -27 dc 15 60 0.12 0.13 30 19 8 > ../logs/kdc8_cli_-27_si30.txt 2>&1
python hueco8.py cli largo -27 dc 15 60 0.12 0.13 3 19 8 > ../logs/kdc8_cli_-27_si3.txt 2>&1
echo FIN > ../logs/FIN_SIM2
/tmp/claude-1000/s/890697729072/scratchpad/verif8/suite/run.sh

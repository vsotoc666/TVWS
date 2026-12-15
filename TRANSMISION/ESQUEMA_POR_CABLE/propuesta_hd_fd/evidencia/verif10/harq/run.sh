#!/bin/bash
source ~/envs/SDR/bin/activate
cd /tmp/claude-1000/s/890697729072/scratchpad/verif10/harq
for f in una hd_una dos sandwich hd_dos tres; do python3 buscar10.py $f > log_$f.txt 2>&1; done
python3 buscar10.py una doble > log_una_doble.txt 2>&1
echo FIN > FIN

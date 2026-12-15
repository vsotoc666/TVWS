#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif9/harq
printf '%s\n' "5 2 1 0 r8|vida_dmax5_doble" "4 2 1 0 r8|vida_dmax4_doble" "4 2 0 0 r8|vida_dmax4_doble_sin2a" "4 1 0 0 r8|vida_dmax4_uno_sin2a" "4 1 1 0 v6|vida_dmax4_respaldo" "4 2 1 0 v6|vida_dmax4_respaldo_doble" "4 0 0 1 r8|vs2_dmax4_sinperd" "4 1 1 1 r8|vs2_dmax4_uno2a" "5 0 0 1 r8|vs2_dmax5_sinperd" | \
 xargs -P 9 -d '\n' -I{} bash -c 'j="{}"; python vida9.py ${j%%|*} > ${j##*|}.txt 2>&1'
echo FIN > FIN

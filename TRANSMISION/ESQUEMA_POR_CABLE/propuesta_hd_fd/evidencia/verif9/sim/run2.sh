#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema
cat /tmp/claude-1000/s/890697729072/scratchpad/verif9/sim/jobs2.txt | xargs -P 18 -d '\n' -I{} bash -c 'j="{}"; args="${j%%|*}"; name="${j##*|}"; python /tmp/claude-1000/s/890697729072/scratchpad/verif9/sim/hueco9.py $args > /tmp/claude-1000/s/890697729072/scratchpad/verif9/logs/$name.txt 2>&1'
echo FIN > /tmp/claude-1000/s/890697729072/scratchpad/verif9/logs/FIN_SIM2

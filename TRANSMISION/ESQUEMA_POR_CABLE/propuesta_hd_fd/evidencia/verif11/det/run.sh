#!/bin/bash
source ~/envs/SDR/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore
cd /tmp/claude-1000/s/890697729072/scratchpad/verif11/det; mkdir -p logs
cat jobs.txt | xargs -P 16 -d '\n' -I{} bash -c 'python det11.py {} 2>/dev/null' > logs/todo.txt
echo FIN >> logs/todo.txt

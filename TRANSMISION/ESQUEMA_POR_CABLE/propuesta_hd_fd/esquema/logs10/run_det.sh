#!/bin/bash
source ~/envs/SDR/bin/activate; export PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema
cat logs10/jobs_det.txt | xargs -P 16 -d '\n' -I{} bash -c 'j="{}"; python det10p.py ${j%%|*} 2>/dev/null > logs10/${j##*|}.txt'
echo FIN > logs10/FIN_DET

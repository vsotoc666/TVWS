#!/bin/bash
source ~/envs/SDR/bin/activate; export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif10/det; mkdir -p logs
cat jobs.txt | xargs -P 8 -d '\n' -I{} bash -c 'j="{}"; IFS="|" read -r A N <<< "$j"; python det10.py $N $A > "logs/$(echo $A | tr " " "_").txt" 2>&1'
echo FIN > logs/FIN

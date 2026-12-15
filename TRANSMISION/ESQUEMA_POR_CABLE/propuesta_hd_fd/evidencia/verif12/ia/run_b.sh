export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif12/ia
tac esc.txt | head -16 | xargs -P 6 -I{} bash -c '~/envs/IA/bin/python ia_v12.py {} 60 > logs_b/{}.txt 2> logs_b/{}.err'
echo FIN > logs_b/FIN

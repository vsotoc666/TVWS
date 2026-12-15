export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif12/ia
while [ ! -f logs/FIN ]; do sleep 20; done
cat esc2.txt | xargs -P 6 -I{} bash -c '~/envs/IA/bin/python ia_v12.py {} 60 > logs/{}.txt 2> logs/{}.err'
echo FIN > logs/FIN2

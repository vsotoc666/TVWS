source ~/envs/SDR/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif12/sim
cat jobs2.txt | xargs -P 7 -d '\n' -I{} bash -c 'j="{}"; IFS="|" read -r OUT ARGS <<< "$j"; python h12.py $ARGS > logs/$OUT.txt 2>logs/$OUT.err'
echo FIN > logs/FIN2

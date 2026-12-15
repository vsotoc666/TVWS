source ~/envs/SDR/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore
cd /tmp/claude-1000/s/890697729072/scratchpad/verif11/sim
cat jobs2.txt | xargs -P 12 -d '\n' -I{} bash -c 'j="{}"; IFS="|" read -r OUT ARGS <<< "$j"; python h11.py $ARGS > logs/$OUT.txt 2>/dev/null'
echo FIN > logs/FIN2

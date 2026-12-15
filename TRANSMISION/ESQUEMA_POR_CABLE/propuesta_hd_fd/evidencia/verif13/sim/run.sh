source ~/envs/SDR/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif13/sim
cat jobs.txt | xargs -P 14 -d '\n' -I{} bash -c 'a="{}"; python hw13.py $a > "logs/$(echo $a | tr " " "_").txt" 2>"logs/$(echo $a | tr " " "_").err"'
echo FIN > logs/FIN

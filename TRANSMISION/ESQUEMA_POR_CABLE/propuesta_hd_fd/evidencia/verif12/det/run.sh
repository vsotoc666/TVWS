source ~/envs/SDR/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONWARNINGS=ignore PYTHONDONTWRITEBYTECODE=1
cd /tmp/claude-1000/s/890697729072/scratchpad/verif12/det
cat jobs_pd.txt | xargs -P 7 -d '\n' -I{} bash -c 'python djob.py {} 2>/dev/null' > logs/pd.txt
cat jobs_pfa.txt | xargs -P 7 -d '\n' -I{} bash -c 'python djob.py {} 2>/dev/null' > logs/pfa.txt
NDC=128 ESIM=0 bash -c "grep -E 'ntsc|fuga 80|ntscdc' jobs_pfa.txt | xargs -P 7 -d '\n' -I{} bash -c 'python djob.py {} 2>/dev/null'" > logs/pfa_ndc128.txt
echo FIN >> logs/pfa.txt

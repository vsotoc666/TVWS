cd /tmp/claude-1000/s/890697729072/scratchpad/verif11/ia; mkdir -p logs
export OMP_NUM_THREADS=1 PYTHONWARNINGS=ignore
i=0; while read -r l; do i=$((i+1)); (~/envs/IA/bin/python ia11b.py $l 2>/dev/null > logs/b_$i.txt) & done < jobs.txt; wait; echo FIN > logs/FIN

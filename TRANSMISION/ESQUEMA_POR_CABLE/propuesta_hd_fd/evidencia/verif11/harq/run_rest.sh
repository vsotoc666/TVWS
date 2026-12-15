source ~/envs/SDR/bin/activate
cd /tmp/claude-1000/s/890697729072/scratchpad/verif11/harq
python run_fd.py 3 2 12 nack 1 > log_tres_d2_G12.txt
python run_fd.py 2 1 12 nack 1 > log_dos_d1_G12.txt
echo FIN > FIN

source ~/envs/SDR/bin/activate
cd /tmp/claude-1000/s/890697729072/scratchpad/verif11/harq
python run_fd.py 1 2 0 nack 1 > log_una_d2.txt
python run_fd.py 1 1 0 nack 1 > log_una_d1.txt
for G in 12 10 8 14; do python run_fd.py 2 2 $G nack 1 > log_dos_d2_G$G.txt; done
python run_fd.py 2 1 12 nack 1 > log_dos_d1_G12.txt
python run_fd.py 3 2 12 nack 1 > log_tres_d2_G12.txt
python run_fd.py 2 2 12 nack,perdida 0 > log_dos_d2_G12_1aperdida.txt
echo FIN > FIN

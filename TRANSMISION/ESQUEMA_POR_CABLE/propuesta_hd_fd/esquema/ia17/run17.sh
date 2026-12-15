#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema/ia17
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
: > j1.txt; : > j2.txt
for l in gw cli; do for s in -27 -10 10; do
 for c in 3 30 100 300 1000; do for L in 6 -6; do echo "$l $s 8 $c $L" >> j1.txt; done; done
 for h in hg=1 hg=3 hg=6 hg=-6 hd=1 hd=3; do echo "$l $s 8 3 0 $h" >> j1.txt; done
 echo "$l $s 8 1000 0 hg=6" >> j1.txt
done
 echo "$l -27 8 3 6 solo_on=0" >> j1.txt; echo "$l -27 8 3 6 reest=0" >> j1.txt
 echo "$l -27 8 3 0 hg=0.5 rh=0 crec=0" >> j1.txt
 for s in -10 10; do echo "$l $s 8 3 6 rh=1 crec=0" >> j1.txt; done
 for s in 40 34 32 31 30 29 28 27 26 25 24 22 20 10 0 -10; do for c in 3 10 30 100 300 1000; do echo "$l $s 8 $c 0 geom=nada modo=cpe_simbolo,off F=41" >> j2.txt; done; done
done
xargs -a j1.txt -P 15 -I{} sh -c '~/envs/SDR/bin/python s17.py {}' > logs/r152.jsonl 2> logs/err1.txt; echo FIN > logs/FIN1
xargs -a j2.txt -P 15 -I{} sh -c '~/envs/SDR/bin/python s17.py {}' > logs/modo.jsonl 2> logs/err2.txt; echo FIN > logs/FIN2

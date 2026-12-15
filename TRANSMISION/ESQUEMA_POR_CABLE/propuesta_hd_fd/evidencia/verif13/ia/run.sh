#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/verif13/ia
mkdir -p out
cat jobs.txt | xargs -P 19 -I{} sh -c '~/envs/IA/bin/python h13.py "{}" 60 > "out/$(echo {} | tr ":," "_+").txt" 2>/dev/null'
echo FIN > out/FIN

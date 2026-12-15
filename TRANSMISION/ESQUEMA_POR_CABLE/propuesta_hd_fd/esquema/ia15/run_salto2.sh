#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema/ia15
printf "%s\n" "gw -27 10 3 -6 1" "gw -10 10 3 -6 1" "cli -27 10 3 -6 1" "cli -10 10 3 -6 1" \
 "gw -27 10 100 0 0 cpe_simbolo" "cli -27 10 100 0 0 cpe_simbolo" "gw -10 10 100 0 0 cpe_simbolo" "cli -10 10 100 0 0 cpe_simbolo" \
 "gw -27 10 100 6 1 cpe_simbolo" "cli -27 10 100 6 1 cpe_simbolo" | xargs -P 5 -I{} sh -c '~/envs/SDR/bin/python salto14.py {} 2>&1 | tail -1' > logs/salto14b.txt
echo FIN > logs/FIN_SALTO2

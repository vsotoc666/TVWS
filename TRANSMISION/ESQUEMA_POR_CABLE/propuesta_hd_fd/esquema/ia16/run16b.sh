#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema/ia16
J=()
for l in gw cli; do for s in 20 30 40; do for c in 3 100; do
 J+=("$l $s 6 $c nada 0 0 cpe_simbolo rampa=1 rho_cpe=1" "$l $s 6 $c nada 0 0 cpe_trama rho_cpe=1" "$l $s 6 $c nada 0 0 off rho_cpe=1")
done; done; done
printf "%s\n" "${J[@]}" | xargs -P 6 -I{} sh -c '~/envs/SDR/bin/python s16.py {} 2>&1 | tail -1' > logs/s16b.txt
echo FIN > logs/FIN16b

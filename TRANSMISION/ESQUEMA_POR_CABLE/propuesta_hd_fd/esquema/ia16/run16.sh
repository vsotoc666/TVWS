#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema/ia16
J=()
for l in gw cli; do for s in -27 -10; do
 for h in "hg=0" "hg=1" "hg=3" "hg=6" "hg=-6" "hd=1" "hd=3"; do J+=("$l $s 8 3 real 0 1 cpe_simbolo solo_on=1 rampa=1 rho_cpe=1 rh=1 $h"); done
 for h in "hg=0" "hg=3" "hg=6"; do J+=("$l $s 8 3 real 0 1 cpe_simbolo solo_on=1 rampa=1 rho_cpe=1 rh=2 $h"); done
 for c in 100 1000; do for h in "hg=0" "hg=3"; do J+=("$l $s 8 $c real 6 1 auto solo_on=1 rampa=1 rho_cpe=1 rh=1 $h"); done; done
done; done
printf "%s\n" "${J[@]}" | xargs -P 14 -I{} sh -c '~/envs/SDR/bin/python s16.py {} 2>&1 | tail -1' > logs/s16.txt
echo FIN > logs/FIN16

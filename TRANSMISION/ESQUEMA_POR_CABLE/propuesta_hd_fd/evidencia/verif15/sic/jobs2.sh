#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/verif15/sic
until [ -f ../logs/FIN_SIC ]; do sleep 5; done
J=()
for l in gw cli; do for c in 8 10 15 20; do J+=("D $l -27 4 $c nada 0 0 auto"); done; done
for l in gw cli; do for c in 1000; do J+=("D $l -27 4 $c nada 0 0 cpe_simbolo rampa=1" "D $l -27 4 $c nada 0 0 auto rho_cpe=1 rampa=1"); done; done
for l in gw cli; do J+=("D $l -27 4 100 real 6 1 auto rho_cpe=1 rampa=1 solo_on=1" "D $l -27 4 1000 real 6 1 auto rho_cpe=1 rampa=1 solo_on=1"); done
printf "%s\n" "${J[@]}" | xargs -P 16 -I{} sh -c 'set -- {}; g=$1; shift; ~/envs/SDR/bin/python s15v.py "$@" 2>&1 | tail -1 | sed "s/^/$g /"' > ../logs/sic15v_b.txt
echo FIN > ../logs/FIN_SIC2

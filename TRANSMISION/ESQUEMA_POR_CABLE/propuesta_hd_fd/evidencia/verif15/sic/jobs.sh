#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/verif15/sic
J=()
# A: modo de SIC frente al CFO de la SI (sin silencio)
for l in gw cli; do for s in -27 -10 10; do for c in 3 30 100 300; do
 J+=("A $l $s 6 $c nada 0 0 auto" "A $l $s 6 $c nada 0 0 auto rho_cpe=1" "A $l $s 6 $c nada 0 0 cpe_simbolo" "A $l $s 6 $c nada 0 0 cpe_simbolo rampa=1")
done; done; done
# B: R14-2 (vuelta del TX) geometria del proponente y geometria real de S
for l in gw cli; do for s in -27 -10; do
 for c in 3 100; do for L in 0 6 -6; do
  J+=("B $l $s 8 $c real $L 1 cpe_simbolo solo_on=1 rampa=1" "B $l $s 8 $c real $L 1 cpe_simbolo rampa=1" "B $l $s 8 $c prop $L 1 cpe_simbolo rampa=1")
 done; done
 J+=("B $l $s 8 3 real 6 0 cpe_simbolo solo_on=1" "B $l $s 8 3 real 6 1 cpe_trama solo_on=1" "B $l $s 8 100 real 0 1 auto solo_on=1")
done; done
# C: cambio de H_SI al volver
for l in gw cli; do for s in -27 -10; do for h in "hg=1" "hg=3" "hg=6" "hg=-6" "hd=1" "hd=3" "hg=0.5"; do
 J+=("C $l $s 8 3 real 0 1 cpe_simbolo solo_on=1 $h")
done; done; done
printf "%s\n" "${J[@]}" | xargs -P 16 -I{} sh -c 'set -- {}; g=$1; shift; ~/envs/SDR/bin/python s15v.py "$@" 2>&1 | tail -1 | sed "s/^/$g /"' > ../logs/sic15v.txt
echo FIN > ../logs/FIN_SIC

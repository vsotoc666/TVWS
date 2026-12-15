#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema/ia15
jobs=()
for lado in gw cli; do for sir in -27 -10 10; do for cfo in 3 100; do
  jobs+=("$lado $sir 10 $cfo 0 0")
done; done; done
for lado in gw cli; do for sir in -27 -10; do
  jobs+=("$lado $sir 10 3 6 0" "$lado $sir 10 3 6 1" "$lado $sir 10 3 -6 1" "$lado $sir 10 3 0 1")
  jobs+=("$lado $sir 10 3 0 0 cpe_trama" "$lado $sir 10 3 0 0 off")
done; done
printf "%s\n" "${jobs[@]}" | xargs -P 8 -I{} sh -c '~/envs/SDR/bin/python salto14.py {} 2>&1 | tail -1' > logs/salto14.txt
echo FIN > logs/FIN_SALTO

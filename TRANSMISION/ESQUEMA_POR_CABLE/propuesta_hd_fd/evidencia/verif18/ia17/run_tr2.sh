#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema/ia17
rm -f logs/tr17_*.txt logs/trj_*; i=0
E='"escs":["ok","no_oye","viejo","mezcla","arranque_oc","no_oye+arranque_oc","viejo+arranque_oc","mezcla+arranque_oc","uno_libre","vencido","vencido+arranque_oc","solo_51","nada"]'
L='"pfa":0.05,"p_dec":0.7,"p_ul":0.7'
F='"escs":["no_oye+arranque_oc","viejo+arranque_oc","uno_libre","mezcla+arranque_oc","vencido+arranque_oc","solo_51"]'
for j in '' '"TR":1.0,' '"TR":10.0,' '"TR":28.0,' '"nver":3,' '"nver":4,' '"nver":7,' '"nver":7,"faltan":6,' '"nver":7,"DC":600,"N":0,' '"pfa":0.05,' '"pfa":0.18,' "$L," '"pfa":0.18,"p_dec":0.7,"p_ul":0.7,'; do i=$((i+1)); echo "{$j$E}" > logs/trj_$i.json; done
for N in 1 3 5; do i=$((i+1)); echo "{\"N\":$N,$L,$F}" > logs/trj_$i.json; done
seq 1 $i | xargs -P 12 -I{} sh -c 'python3 tr17.py 3000 "$(cat logs/trj_{}.json)" > logs/tr17_{}.txt 2>&1'
echo FIN > logs/FINTR

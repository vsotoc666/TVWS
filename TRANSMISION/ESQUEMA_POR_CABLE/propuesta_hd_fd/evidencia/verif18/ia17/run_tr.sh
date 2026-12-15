#!/bin/bash
cd /tmp/claude-1000/s/890697729072/scratchpad/esquema/ia17
J=()
J+=('{}' '{"TR":1.0}' '{"TR":10.0}' '{"TR":28.0}' '{"TR":40.0}')                       # referencia y T_retune
J+=('{"nver":3}' '{"nver":4}' '{"nver":7}' '{"nver":3,"faltan":3}' '{"nver":7,"faltan":6}')   # tamano de L_G
J+=('{"pfa":0.05}' '{"pfa":0.18}' '{"pfa":0.05,"p_dec":0.7,"p_ul":0.7}' '{"pfa":0.18,"p_dec":0.7,"p_ul":0.7}')
for N in 1 2 5 0; do J+=("{\"N\":$N,\"pfa\":0.05,\"p_dec\":0.7,\"p_ul\":0.7,\"escs\":[\"no_oye+arranque_oc\",\"viejo+arranque_oc\",\"uno_libre\",\"mezcla+arranque_oc\",\"vencido+arranque_oc\",\"solo_51\"],\"TMAX\":400000}"); done
J+=('{"N":3,"pfa":0.05,"p_dec":0.7,"p_ul":0.7,"escs":["mezcla+arranque_oc","solo_51"]}' '{"escs":["solo_51","nada"]}' '{"nver":4,"escs":["solo_51","mezcla+arranque_oc"]}')
i=0; for j in "${J[@]}"; do i=$((i+1)); echo "$i"; printf "%s" "$j" > logs/trj_$i.json; done | xargs -P 12 -I{} sh -c 'python3 tr17.py 2000 "$(cat logs/trj_{}.json)" > logs/tr17_{}.txt 2>&1'
echo FIN > logs/FINTR

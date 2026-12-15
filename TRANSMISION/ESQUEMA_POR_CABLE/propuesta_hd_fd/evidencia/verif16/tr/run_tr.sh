cd /tmp/claude-1000/s/890697729072/scratchpad/verif16/tr
P=~/envs/SDR/bin/python
i=0
while IFS= read -r c; do
  i=$((i+1)); $P tr16v.py 1000 "$c" > ../logs/tr16v_$i.txt 2>&1 &
done <<'LIST'
{"TR_G": 3.6, "TR_C": 3.6}
{"TR_G": 3.6, "TR_C": 3.6, "TONOFF_G": 4.313}
{"TR_G": 3.6, "TR_C": 3.6, "TONOFF_G": 4.313, "deriva": 0.01}
{"TR_G": 1.0, "TR_C": 1.0, "TONOFF_G": 4.313, "pfa": 0.18}
{"TR_G": 3.6, "TR_C": 3.6, "TONOFF_G": 4.313, "pfa": 0.18, "p_dec": 0.7, "p_ul": 0.7}
{"TR_G": 10.0, "TR_C": 10.0, "TONOFF_G": 4.313}
{"TR_G": 30.0, "TR_C": 30.0, "TONOFF_G": 4.313}
{"TR_G": 1.0, "TR_C": 1.0, "lg_regla": "sin_tope", "escs": ["cap9"]}
LIST
wait
echo FIN > ../logs/FIN_tr2

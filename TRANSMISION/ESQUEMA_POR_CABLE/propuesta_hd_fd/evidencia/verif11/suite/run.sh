#!/bin/bash
source ~/envs/SDR/bin/activate
export PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
R=/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas
O=/tmp/claude-1000/s/890697729072/scratchpad/verif11/suite
python -c "from gnuradio import gr, blocks; print('GR', gr.version())" > $O/env.txt 2>&1
run(){ d=$1; f=$2; n=$3; (cd $R/$d && timeout 1200 python $f) > $O/$n.txt 2>&1; echo "$n exit=$?" >> $O/resumen.txt; }
: > $O/resumen.txt
run fase1_unitarias/prueba04_mac_encap_decap test_mac_frame.py p04
run fase1_unitarias/prueba05_fec_roundtrip test_fec_roundtrip.py p05
run fase1_unitarias/prueba05_fec_roundtrip test_puncturing_r34.py p05r34
run fase1_unitarias/prueba06_mod_demod_roundtrip test_mod_demod_roundtrip.py p06
run fase1_unitarias/prueba07_pdu_tagged_stream test_pdu_tagged_stream.py p07
run fase2_integracion_por_pares/prueba10_ofdm_tx test_ofdm_tx.py p10
run fase2_integracion_por_pares/prueba11_rx_completo test_rx_completo.py p11
run fase3_loopback_completo/prueba13_canal_sintetico test_canal_sintetico.py p13
run fase3_loopback_completo/prueba14_paquete_grande test_prueba14.py p14
run fase3_loopback_completo/prueba16_trama_slot test_trama_slot.py p16
(cd /home/victors/Desktop/VRI/TVWS && timeout 600 python -m unittest SDR.test_inband_control) > $O/inband.txt 2>&1; echo "inband exit=$?" >> $O/resumen.txt
echo DONE >> $O/resumen.txt

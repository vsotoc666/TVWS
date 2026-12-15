#!/bin/bash
source ~/envs/SDR/bin/activate
export PYTHONDONTWRITEBYTECODE=1
V=/tmp/claude-1000/s/890697729072/scratchpad/verif5
R=/home/victors/Desktop/VRI/TVWS
P=$R/TRANSMISION/pruebas
python -c "from gnuradio import gr, blocks; print('GR', gr.version())" > $V/env.log 2>&1
python -c "import numpy; print('numpy', numpy.__version__)" >> $V/env.log 2>&1
run(){ d=$1; f=$2; (cd $d && timeout 900 python $f > $V/$(basename $f .py).log 2>&1; echo "$f rc=$?" >> $V/rc.log); }
: > $V/rc.log
run $P/fase1_unitarias/prueba04_mac_encap_decap test_mac_frame.py
run $P/fase1_unitarias/prueba05_fec_roundtrip test_fec_roundtrip.py
run $P/fase1_unitarias/prueba05_fec_roundtrip test_puncturing_r34.py
run $P/fase1_unitarias/prueba06_mod_demod_roundtrip test_mod_demod_roundtrip.py
run $P/fase1_unitarias/prueba07_pdu_tagged_stream test_pdu_tagged_stream.py
run $P/fase2_integracion_por_pares/prueba10_ofdm_tx test_ofdm_tx.py
run $P/fase2_integracion_por_pares/prueba11_rx_completo test_rx_completo.py
run $P/fase3_loopback_completo/prueba13_canal_sintetico test_canal_sintetico.py
run $P/fase3_loopback_completo/prueba14_paquete_grande test_prueba14.py
run $P/fase3_loopback_completo/prueba16_trama_slot test_trama_slot.py
(cd $R && timeout 600 python -m unittest SDR.test_inband_control > $V/unittest_inband.log 2>&1; echo "unittest rc=$?" >> $V/rc.log)
echo DONE >> $V/rc.log

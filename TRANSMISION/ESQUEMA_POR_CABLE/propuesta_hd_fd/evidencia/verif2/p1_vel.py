import sys, time, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip")
import ccsds_fec as R
from gnuradio import gr, fec, blocks
rng = np.random.default_rng(1); L=1500
fr = rng.integers(0,256,L,dtype=np.uint8).tobytes()
soft = np.array(R.simbolos_a_soft(R.codificar(fr)), np.float32)
N=500; s=np.tile(soft,N)
tb = gr.top_block(); src = blocks.vector_source_f(s, False); d = fec.decode_ccsds_27_fb(); snk = blocks.vector_sink_b()
tb.connect(src,d,snk); t=time.time(); tb.run(); dt=time.time()-t; o=bytes(snk.data())
ok=[o[4+i*1504:4+i*1504+L]==fr for i in range(N)]
print(f"ccsds_27_fb: {N*L*8/dt/1e6:.2f} Mbit/s info; frames ok {sum(ok)}/{N}; ok tras 2^23: {sum(ok[349:])}/{N-349}")
bad=[i for i in range(349,N) if not ok[i]]; 
# cc_decoder
nb=L*8
b = np.concatenate([np.unpackbits(np.frombuffer(fr,np.uint8)), np.zeros(6,np.uint8)])
enc = fec.cc_encoder.make(nb,7,2,[109,79],0,fec.CC_TERMINATED,False)
tb=gr.top_block(); a=blocks.vector_source_b(np.unpackbits(np.frombuffer(fr,np.uint8)).tolist(),False); e=fec.extended_encoder(enc,threading=None,puncpat='11'); k=blocks.vector_sink_b(); tb.connect(a,e,k); tb.run()
c=np.array(k.data(),np.float32); print("cc_encoder salida por frame:", len(c), "(=2*(12000+6))")
sc = np.tile((2*c-1)*0.8, N).astype(np.float32)
dec = fec.cc_decoder.make(nb,7,2,[109,79],0,-1,fec.CC_TERMINATED,False)
tb=gr.top_block(); a=blocks.vector_source_f(sc,False); d2=fec.extended_decoder(dec,threading=None,ann=None,puncpat='11'); k=blocks.vector_sink_b(); tb.connect(a,d2,k)
t=time.time(); tb.run(); dt=time.time()-t; ob=np.array(k.data(),np.uint8)
okc=sum(np.packbits(ob[i*nb:(i+1)*nb]).tobytes()==fr for i in range(N))
print(f"cc_decoder: {N*nb/dt/1e6:.2f} Mbit/s info; frames ok {okc}/{N}; simbolos {len(sc)/1e6:.1f} M")

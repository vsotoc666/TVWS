import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase1_unitarias/prueba05_fec_roundtrip")
import ccsds_fec as R
from gnuradio import gr, fec, blocks
L=200; NF=600
P80211=(1,1,1,0,0,1); PHOY=R.PATRON_PERFORADO_3_4
def own_enc(bits):
    g1=np.array([int(c) for c in format(0o133,'07b')]); g2=np.array([int(c) for c in format(0o171,'07b')])
    b=np.asarray(bits,int); a=np.convolve(b,g1)[:len(b)]&1; c=np.convolve(b,g2)[:len(b)]&1
    o=np.empty(2*len(b),np.uint8); o[0::2]=a; o[1::2]=c; return o
def cc_dec(llrs, nb, esc):
    dec=fec.cc_decoder.make(nb,7,2,[109,79],0,-1,fec.CC_TERMINATED,False)
    tb=gr.top_block(); a=blocks.vector_source_f(np.concatenate([np.clip(l/esc,-1.27,1.27) for l in llrs]).astype(np.float32),False)
    d=fec.extended_decoder(dec,threading=None,ann=None,puncpat='11'); k=blocks.vector_sink_b(); tb.connect(a,d,k); tb.run()
    o=np.array(k.data(),np.uint8); return [o[i*nb:(i+1)*nb] for i in range(len(llrs))]
def cs_dec(llrs, nbytes, esc):
    R._dec_tb=None  # decoder nuevo por lote (evita el bug de 2^23)
    s=np.concatenate([np.clip(l/esc,-1.27,1.27) for l in llrs]).astype(np.float32)
    o=bytes(R._get_decoder()[0] and b"") 
    tb,src,snk=R._get_decoder(); src.set_data(s.tolist()); tb.run(); o=bytes(snk.data()); snk.reset()
    return [o[4+i*(nbytes+4):4+i*(nbytes+4)+nbytes] for i in range(len(llrs))]
def run(ebn0, pat, rng):
    frs=[rng.integers(0,256,L,dtype=np.uint8).tobytes() for _ in range(NF)]
    res={}
    # misma realizacion de canal para ambos: BPSK, R=3/4 -> Es/N0 = Eb/N0 + 10log10(0.75)
    esn0=ebn0+10*np.log10(0.75); s2=10**(-esn0/10)
    llr_cc, llr_cs = [], []
    for f in frs:
        bits=np.unpackbits(np.frombuffer(f,np.uint8))
        for kind in ("cc","cs"):
            bb = np.concatenate([bits,np.zeros(6,np.uint8)]) if kind=="cc" else np.unpackbits(np.frombuffer(f+bytes(4),np.uint8))
            m=own_enc(bb); mask=np.resize(np.array(pat,bool),len(m))
            x=2.0*m[mask]-1; y=x+np.sqrt(s2/2)*rng.standard_normal(len(x)); llr=4*y/s2
            full=np.zeros(len(m)); full[mask]=llr
            (llr_cc if kind=="cc" else llr_cs).append(full)
    for esc in (1,2,4,8,16):
        oc=cc_dec(llr_cc,L*8,esc); per_cc=np.mean([np.packbits(o).tobytes()!=f for o,f in zip(oc,frs)])
        os_=cs_dec(llr_cs,L,esc); per_cs=np.mean([o!=f for o,f in zip(os_,frs)])
        res[esc]=(per_cc,per_cs)
    return res
for pat,nm in ((P80211,"3/4 802.11"),(PHOY,"3/4 repo")):
    for eb in (3.5,4.5):
        r=run(eb,pat,np.random.default_rng(5))
        print(nm, f"Eb/N0 {eb}", "  ".join(f"esc{e}: cc {a:.3f} ccsds {b:.3f}" for e,(a,b) in r.items()), flush=True)

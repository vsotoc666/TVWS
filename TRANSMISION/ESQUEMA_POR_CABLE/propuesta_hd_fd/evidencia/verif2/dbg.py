import numpy as np
exec(open('p1_punc.py').read().split("for pat,nm")[0])
rng=np.random.default_rng(0)
f=rng.integers(0,256,L,dtype=np.uint8).tobytes(); bits=np.unpackbits(np.frombuffer(f,np.uint8))
m=own_enc(np.concatenate([bits,np.zeros(6,np.uint8)])); llr=(2.0*m-1)*4
o=cc_dec([llr],L*8,4)[0]; print("cc 1/2 sin ruido ok:", np.packbits(o).tobytes()==f, len(o))
m2=own_enc(np.unpackbits(np.frombuffer(f+bytes(4),np.uint8))); o2=cs_dec([(2.0*m2-1)*4],L,4)[0]; print("ccsds ok:", o2==f)

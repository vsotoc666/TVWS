import numpy as np
from scipy.optimize import brentq
U=[1.3,4.3,6.9,9.9,13.2,17.4,18.8,20.1,24.0,25.6]
lin=lambda x:10**(x/10); db=lambda x:10*np.log10(x)
def sinr(S,snr,E,G): return db(1/(1/lin(snr)+1/lin(E)+lin(-(S+G))))
for (E,G,ctl) in ((34.5,39.3,-24),(34.5,39.3,-27),(34.5,39.7,-24)):
  print(f"E={E} G={G} ctl={ctl}")
  for snr in (39.0,28.07):
    techo=db(1/(1/lin(snr)+1/lin(E)))
    row=[]
    for m,u in enumerate(U):
      if techo-3<u: row.append(f"MCS{m}: inalcanzable"); continue
      S=brentq(lambda S: sinr(S,snr,E,G)-3-u,-80,80)
      ge=max(S,ctl) if snr==39.0 else S
      row.append(f"MCS{m}: piso {S:.2f} gate {ge:.2f} I>={20+ge:+.2f}")
    print(f"  SNR {snr} techo {techo:.2f}"); [print("   ",r) for r in row]

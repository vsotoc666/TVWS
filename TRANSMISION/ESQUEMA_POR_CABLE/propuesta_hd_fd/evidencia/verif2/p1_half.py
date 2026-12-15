import numpy as np
exec(open('p1_punc.py').read().split("for pat,nm")[0])
for eb in (1.0,1.5):
    r=run(eb+10*np.log10(0.75)-10*np.log10(0.5)+0, (1,1), np.random.default_rng(5))  # truco: run usa R=3/4 en Es/N0; compenso
    print("1/2 Eb/N0",eb, "  ".join(f"esc{e}: cc {a:.3f} ccsds {b:.3f}" for e,(a,b) in r.items()), flush=True)

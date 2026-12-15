import sys, json
import numpy as np
import trama
from sim_fd import correr
from SDR.inband_control import InbandPacketBuilder
modo = sys.argv[1]
rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 1)

def prof(**kw):
    a = correr(-40, snr_db=80, rng=rng, sic=False, **kw)
    b = correr(-40, snr_db=80, rng=rng, **kw)
    return b["sinr_dat"] - a["sinr_dat"], b["sinr_ctl"] - a["sinr_ctl"]

if modo == "sens":
    for et, kw in (("base (EVM -40, PN 0.13, 12 b)", {}), ("EVM TX -35 dB", {"evm_db": -35.5}),
                   ("EVM TX -45 dB", {"evm_db": -45.5}), ("sin EVM aditiva", {"evm_db": None}),
                   ("PN 0.5 deg", {"pn_deg": 0.5}), ("PN 0.05 deg", {"pn_deg": 0.05}),
                   ("ADC 10 bits", {"adc_bits": 10}), ("sin ADC", {"adc_bits": 0}), ("M = 2 tramas", {"M": 2}),
                   ("CPE sin suavizar", {"suavizar_cpe": False})):
        d, c = prof(**kw)
        print(f"{et:32s} prof. SIC datos {d:5.1f} dB, control {c:5.1f} dB", flush=True)
elif modo == "alin":
    for var in (sys.argv[3],) if len(sys.argv) > 3 else ("td", "fd"):
        for de in (0, -8, -16, -32, -40, -48, -52, -56, -60, -62, 2, 4, 8, 16, 32):
            d, c = prof(delta=de, variante=var)
            print(f"{var} Delta {de:4d} muestras: prof. SIC {d:5.1f} dB", flush=True)
elif modo.startswith("ctl"):
    variante = modo.split("_")[1]   # sic, nosic, misma
    sirs = {"sic": (-25, -30, -33, -36, -39, -42, -45), "nosic": (5, 0, -5, -10, -15),
            "misma": (-25, -30, -33, -36, -39, -42, -45), "mismanosic": (5, 0, -5, -10)}[variante]
    trama.MISMA_REJILLA = variante.startswith("misma")
    for s in sirs:
        ok = tot = 0
        sd = sc = 0
        for _ in range(8):
            F = 20
            w = [InbandPacketBuilder.build_format_c(2, 0, -60 + rng.uniform(-20, 20), rng.uniform(0, 40)) for _ in range(F + 1)]
            o = correr(s, snr_db=39, rng=rng, F=F, words_ul=w, sic=not variante.endswith("nosic"))
            ok += o["ctl_ok"]; tot += o["ctl_tot"]; sd += o["sinr_dat"]; sc += o["sinr_ctl"]
        print(f"{variante} SIR_in {s:4d} dB: control OK {ok}/{tot} ({ok/tot:.3f}); SINR datos {sd/8:5.1f}, control {sc/8:5.1f}", flush=True)

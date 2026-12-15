"""verif11: ¿un UL no detectado puede hacer que la CNN declare libre un canal que sin UL veria ocupado?
VS1 (LO en el centro del activo A, 4.17 ms). Senales de verif11/det/det11.py. Modelo ONNX del repo (solo lectura).
Pareado: misma realizacion de ruido/primario/adyacente con y sin UL. Reporta prob_ocupado de A y de los vecinos."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA"); sys.path.insert(0, "/tmp/claude-1000/s/890697729072/scratchpad/verif11/det")
import nucleo as Nu, det11 as D
from inferencia import ChannelClassifier
modelo = sys.argv[1]; n = int(sys.argv[2])
clf = ChannelClassifier(f"/home/victors/Desktop/VRI/TVWS/IA/{modelo}/spectral_sense.onnx")
FS = D.FS; N = int(4.17e-3 * FS); fA = Nu.centro_canal_mhz(30)
rng = np.random.default_rng(1111)
piso = np.mean([Nu.calcular_psd(D.ruido(N, rng)) for _ in range(40)], axis=0)
cA, cm, cp = 30, 29, 31
def probs(r):
    res = clf.classify_captura(r, fA, piso)["canales"]
    return [res.get(c, {}).get("prob_ocupado", np.nan) for c in (cm, cA, cp)]
print(f"modelo {modelo}, VS1 en canal {cA} (LO {fA} MHz), {n} pares por punto; columnas: p(canal {cm}) p({cA}=activo) p({cp})")
for adj in (None, 40, 60):
    for prim in (None, -8, -5, -3, 0, 5):
        for ul in (25, 39):
            fl = []; base = []; con = []
            for _ in range(n):
                s = int(rng.integers(1 << 30)); r0 = np.random.default_rng(s)
                x = D.ruido(N, r0) + D.fuga(N, r0, 30, 0.0)
                if adj is not None: x = x + D.adyacente(N, r0, adj, +6e6)
                if prim is not None:
                    x = x + D.isdb(N, r0, D.pw(prim), 3, 1/8)                  # primario debil en el activo
                    x = x + D.mezclar(D.isdb(N, r0, D.pw(prim), 3, 1/8), -6e6)  # y en el vecino -6 (canal 29)
                u = D.mezclar(D.ofdm_propio(N, r0, D.pw(ul)), 0.0)
                p0 = probs(x); p1 = probs(x + u)
                base.append(p0); con.append(p1)
            base = np.array(base); con = np.array(con)
            u_l = 0.20
            # transicion peligrosa: ocupado sin UL -> libre con UL (para el canal con primario) o en general p baja
            flip = [(np.sum((base[:, i] >= u_l) & (con[:, i] < u_l))) for i in range(3)]
            print(f"adj {adj} prim {prim} UL {ul}: sin UL p_med {np.round(np.nanmedian(base,0),3)} min {np.round(np.nanmin(base,0),3)} | "
                  f"con UL p_med {np.round(np.nanmedian(con,0),3)} min {np.round(np.nanmin(con,0),3)} | ocupado->libre por el UL {flip} | "
                  f"libres sin UL {[int(np.sum(base[:,i]<u_l)) for i in range(3)]} con UL {[int(np.sum(con[:,i]<u_l)) for i in range(3)]}", flush=True)

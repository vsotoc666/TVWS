"""verif10: coherencia de R9-4/R9-5 con IA/nucleo.py (solo lectura). Para una captura re-sintonizada en geometria VS1
sobre el canal objetivo a k canales del activo (Delta = f_TX - f_LO_RX = -6k MHz) y para VS2 (LO en un borde):
 - si el detector de R9-5 aplica (|Delta| <= 6.4 MHz) -> si no, 'sin verificacion' -> no libera ni confirma (R9-4 (3));
 - donde cae el alias Delta_a y si toca tramos del canal objetivo (R9-4 (1)-(2));
 - fraccion visible del objetivo (nucleo.fraccion_visible) y FRACCION_DECISION."""
import sys, numpy as np
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/IA")
import nucleo as N
ft = N.frecuencias_tramos_mhz()
def alias(d): return ((d + 9.216) % 18.432) - 9.216
print("Captura re-sintonizada en geometria VS1 (LO en el centro del canal objetivo), activo a k canales:")
for k in range(1, 9):
    for s in (+1, -1):
        D = -6.0 * k * s        # f_TX - f_LO_RX
        verif = abs(D) <= 6.4
        da = alias(D) if abs(D) > 9.216 else None
        tramos_obj = np.nonzero(N.mascara_tramos(0.0))[0]
        toca = False
        if da is not None:
            i = int(np.argmin(np.abs(ft - da))); excl = {i - 1, i, i + 1}
            toca = bool(excl & set(tramos_obj))
        conf = verif and not toca
        if s == 1:
            print(f"  k={k} Delta={D:+.1f} MHz: detector aplica={verif}; alias={'%.3f' % da if da is not None else '-'} toca objetivo={toca} -> puede confirmar={conf}")
print("VS2 (LO en el borde): Delta del activo = +-3, +-9, +-15 ... -> detector aplica solo con |Delta|=3")
for m in range(0, 5):
    D = 3.0 + 6 * m
    print(f"  Delta={D:+.1f}: detector={abs(D) <= 6.4} alias={'%.3f' % alias(D) if abs(D) > 9.216 else '-'}")
print("fraccion visible de los vecinos en VS1 (+-6 MHz):", round(N.fraccion_visible(6.0), 3), "FRACCION_DECISION", N.FRACCION_DECISION,
      "MEDIA_BANDA_UTIL_MHZ", N.MEDIA_BANDA_UTIL_MHZ, "MEDIA_ZONA_DC_MHZ", N.MEDIA_ZONA_DC_MHZ)
print("tramos del canal a +6 MHz que caen fuera de la banda util:",
      int(np.sum((np.abs(ft - 6.0) <= N.MEDIA_VENTANA_CANAL_MHZ) & (np.abs(ft) > N.MEDIA_BANDA_UTIL_MHZ))))

"""Verificador 9 (R8-4): falsas alarmas y deteccion del preambulo UL en la ventana de la VS1 con el detector del repo
(trama_slot.sincronizar: Schmidl-Cox + correlacion cruzada con el preambulo UL). Ventana = silencio comun de 33290
muestras. Escenarios: ruido solo; ruido + tono de fuga del TX propio (30 dB sobre el ruido, CFO 3/100 Hz); y UL
contaminante (preambulo + slot UL) a SNR -5/0/5 dB. uso: pfa9.py n"""
import sys, os
sys.path.insert(0, "/home/victors/Desktop/VRI/TVWS/TRANSMISION/pruebas/fase3_loopback_completo/prueba16_trama_slot")
import numpy as np, trama_slot as TS
n = int(sys.argv[1]); rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 4242); W = 33290
def ruido(N): return (rng.standard_normal(N) + 1j * rng.standard_normal(N)) / np.sqrt(2)
res = {}
for esc in ("ruido", "tono30dB_3Hz", "tono30dB_100Hz", "tono45dB_100Hz", "DLpropio_20dB"):
    det = 0
    for _ in range(n):
        r = ruido(W); t = np.arange(W)
        if esc.startswith("tono"):
            a = 10 ** (int(esc[4:6]) / 20); hz = float(esc.split("_")[1][:-2])
            r = r + a * np.exp(1j * (2 * np.pi * hz * t / 6.144e6 + rng.uniform(0, 6.28)))
        if esc.startswith("DLpropio"):   # preambulo DL residual (direccion contraria) 20 dB sobre el ruido
            p = TS.ifft_mas_cp(TS.simbolo_preambulo("DL")); p = p / np.sqrt(np.mean(np.abs(p) ** 2)) * 10
            r[5000:5000 + len(p)] += p
        det += TS.sincronizar(r, "UL") is not None
    res[esc] = det
    print(f"V9 falsa alarma UL en ventana VS1 ({W} muestras), {esc}: {det}/{n}", flush=True)
for snr in (-5, 0, 5, 10):
    det = 0
    for _ in range(n // 4):
        r = ruido(W); p = TS.ifft_mas_cp(TS.simbolo_preambulo("UL")); p = p / np.sqrt(np.mean(np.abs(p) ** 2)) * 10 ** (snr / 20)
        ini = int(rng.integers(0, W - 3 * len(p))); r[ini:ini + len(p)] += p * np.exp(2j * np.pi * 0.12 * np.arange(len(p)) / 512)
        det += TS.sincronizar(r, "UL") is not None
    print(f"V9 deteccion de UL contaminante (solo preambulo), SNR {snr} dB, CFO 0.12: {det}/{n//4}", flush=True)

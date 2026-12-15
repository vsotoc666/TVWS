"""Perdida de estimacion de canal: estimador de hoy (Prueba 16: LS por simbolo +
interpolacion lineal) vs propuesto (todos los pilotos + preambulo, CPE por
simbolo, SFO desde el CFO, suavizado en retardo). Trama de N_SIM_SLOT simbolos
de phy.py: v6/v7 20 simbolos con CP 128 (ESQ_CP=18: 22 con CP 64); taps del
suavizado -8..CP+7 (ESQ_TAPS_MAX para acortarlos).
Tambien valida el estimador de SNR (dejar-uno-afuera de hoy vs residuo nuevo).

Perdida = 10 log10(MSE con canal estimado / MSE con canal genio), sobre las
subportadoras de datos de n = 2..N_SIM_SLOT-1.
"""
import sys
import numpy as np
from phy import FFT, CP, LSIM, N_SIM_SLOT, DC, POOL, datos, offset, pilotos, valores_piloto
from trama import (frame_aleatorio, a_tiempo, fft_ventana, estimar_canal_propuesto,
                   estimar_canal_hoy, snr_residuo)
from trama_slot import errores_piloto_loo, FACTOR_LOO

FC = 600e6
DF = 12e3

CANALES = {
    "plano": [(0, 1.0)],
    "p16": [(0, 1.0), (9, 0.35 * np.exp(1j * 1.1))],
    "eco40": [(0, 1.0), (17, 0.5 * np.exp(1j * 2.0)), (39, 0.3 * np.exp(-1j * 0.7))],
}


def ruido_fase(n, rms_deg, fc_hz=100e3, fs=6.144e6, rng=None):
    """Proceso de fase con espectro tipo PLL: plano hasta fc, -20 dB/dec arriba."""
    rng = rng or np.random.default_rng()
    w = rng.standard_normal(n) + 0j
    f = np.fft.fftfreq(n, 1 / fs)
    filt = 1 / np.sqrt(1 + (f / fc_hz) ** 2)
    filt[np.abs(f) < 100] = 0
    p = np.real(np.fft.ifft(np.fft.fft(w.real) * filt))
    p *= np.deg2rad(rms_deg) / np.std(p)
    return p


def un_slot(snr_db, canal, mod="64QAM", cfo_res=0.0, sfo_ppm=2.0, pn_deg=0.13 * np.sqrt(2),
            rng=None, retardo_vent=8, comp_sfo=True):
    rng = rng or np.random.default_rng()
    d = "DL"
    vs, sd = frame_aleatorio(d, mod, rng)
    x = a_tiempo(vs)
    h = np.zeros(max(t for t, _ in CANALES[canal]) + 1, complex)
    for t, a in CANALES[canal]:
        h[t] = a
    h /= np.sqrt(np.sum(np.abs(h) ** 2))
    y = np.convolve(x, h)[:len(x)]
    t = np.arange(len(y))
    fase = 2 * np.pi * cfo_res * t / FFT + rng.uniform(0, 2 * np.pi)
    if pn_deg > 0:
        fase = fase + ruido_fase(len(y), pn_deg, rng=rng)
    y = y * np.exp(1j * fase)
    y0 = y.copy()
    sigma2 = 10 ** (-snr_db / 10)          # por subportadora (|H|^2 medio = 1)
    y = y + np.sqrt(sigma2 / 2) * (rng.standard_normal(len(y)) + 1j * rng.standard_normal(len(y)))
    # FFT con la ventana adelantada retardo_vent muestras dentro del CP
    k = np.arange(FFT)
    delta = sfo_ppm * 1e-6
    Ys, Hg = {}, {}
    Hf = np.fft.fftshift(np.fft.fft(h, FFT))
    for n in range(N_SIM_SLOT):
        ini = n * LSIM + CP - retardo_vent
        Y = fft_ventana(y, ini)
        # SFO: rampa de fase por subportadora que crece con el tiempo de la ventana
        tn = ini + FFT / 2
        rampa = 2 * np.pi * (k - DC) * delta * tn / FFT
        Ys[n] = Y * np.exp(1j * rampa)
        # canal genio de este simbolo (sin ruido): CPE medio + SFO + retardo de ventana
        cpe_true = np.mean(fase[ini:ini + FFT])
        Y0 = fft_ventana(y0, ini) * np.exp(1j * rampa)
        Hg[n] = np.where(np.abs(vs[n]) > 0, Y0 / np.where(np.abs(vs[n]) > 0, vs[n], 1), 1)
    sfo_fase = (lambda n, kk: 2 * np.pi * (kk - DC) * delta * (n * LSIM + CP - retardo_vent + FFT / 2) / FFT) if comp_sfo else None
    H, cpe = estimar_canal_propuesto(Ys, vs, d, sfo_fase=sfo_fase)
    mse = {"genio": [], "prop": [], "hoy": []}
    for n in range(2, N_SIM_SLOT):
        di = np.array(datos(offset(n)))
        X = vs[n][di]
        Y = Ys[n][di]
        mse["genio"].append(np.abs(Y - Hg[n][di] * X) ** 2 / np.abs(Hg[n][di]) ** 2)
        Hp = H[di] * np.exp(1j * cpe[n])
        if sfo_fase is not None:
            Hp = Hp * np.exp(1j * sfo_fase(n, di))
        # error de estimacion relativo (aporte de primer orden al MSE post-EQ: |dH|^2 |X|^2 / |H|^2)
        mse["prop"].append(np.abs(Hp - Hg[n][di]) ** 2 * np.abs(X) ** 2 / np.abs(Hg[n][di]) ** 2)
        Hh = estimar_canal_hoy(Ys[n], vs[n], n, d)
        mse["hoy"].append(np.abs(Hh[di] - Hg[n][di]) ** 2 * np.abs(X) ** 2 / np.abs(Hg[n][di]) ** 2)
    out = {k_: float(np.mean(np.concatenate(v))) for k_, v in mse.items()}
    # SNR: dejar-uno-afuera (hoy, sobre la rejilla nueva) y residuo nuevo
    errs = []
    for n in range(1, N_SIM_SLOT):
        e = _loo_nueva(Ys[n], n)
        errs.append(e)
    out["snr_loo"] = float(10 * np.log10(FACTOR_LOO / np.mean(np.abs(np.concatenate(errs)) ** 2)))
    Ysc = {n: Ys[n] * np.exp(-1j * sfo_fase(n, k)) for n in Ys} if sfo_fase else Ys
    out["snr_res"] = float(snr_residuo(Ysc, vs, d, H, cpe)[0])
    out["snr_verdad"] = snr_db
    return out


def _loo_nueva(Y, n):
    idx = np.array(pilotos(offset(n)))
    p = valores_piloto(len(idx))
    Hh = Y[idx] / p
    sel = [i for i in range(2, len(idx) - 2) if np.array_equal(np.diff(idx[i - 2:i + 3]), [8, 8, 8, 8])]
    sel = np.array(sel, int)
    H_loo = (-Hh[sel - 2] + 4 * Hh[sel - 1] + 4 * Hh[sel + 1] - Hh[sel + 2]) / 6
    return Y[idx[sel]] / H_loo - p[sel]


if __name__ == "__main__":
    rng = np.random.default_rng(5)
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    RV = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    print("ventana adelantada", RV, "muestras dentro del CP")
    print("canal  SNR | perdida hoy | perdida prop | SNR LOO | SNR residuo  (verdad)")
    for canal in ("plano", "p16", "eco40"):
        for snr in (5, 15, 25, 32):
            acc = []
            for _ in range(N):
                acc.append(un_slot(snr, canal, cfo_res=0.003 * rng.standard_normal(), rng=rng, retardo_vent=RV))
            g = np.mean([a["genio"] for a in acc])
            ph = 10 * np.log10(1 + np.mean([a["hoy"] for a in acc]) / g)
            pp = 10 * np.log10(1 + np.mean([a["prop"] for a in acc]) / g)
            sl = np.mean([a["snr_loo"] for a in acc])
            sr = np.mean([a["snr_res"] for a in acc])
            srs = np.std([a["snr_res"] for a in acc])
            print(f"{canal:6s} {snr:3d} | {ph:6.2f} dB   | {pp:6.2f} dB    | {sl:6.2f}  | {sr:6.2f} (+-{srs:.2f})  ({snr})", flush=True)
    # sensibilidad: sin compensar SFO, y SFO 2 ppm vs 0
    print("\nSensibilidad (plano, 32 dB):")
    for etiqueta, kw in (("SFO 2 ppm compensado", {}), ("SFO 2 ppm sin compensar", {"comp_sfo": False}),
                         ("sin ruido de fase", {"pn_deg": 0.0}), ("PN 4x datasheet (0.74 deg)", {"pn_deg": 0.74})):
        acc = [un_slot(32, "plano", rng=rng, **kw) for _ in range(N)]
        g = np.mean([a["genio"] for a in acc])
        print(f"  {etiqueta:28s} perdida prop {10*np.log10(1+np.mean([a['prop'] for a in acc])/g):5.2f} dB, "
              f"hoy {10*np.log10(1+np.mean([a['hoy'] for a in acc])/g):5.2f} dB", flush=True)

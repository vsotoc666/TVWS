"""Trama de N_SIM_SLOT simbolos (v6: 20, CP 1/4; ESQ_CP=18: 22, CP 1/8) y receptor de referencia para el esquema
propuesto. Rejilla comun DL/UL: DC #256 nulo, control DL #254/#255/#257,
control UL #252/#253/#259; cada direccion anula el conjunto de la otra.
"""
import numpy as np
from phy import (FFT, CP, LSIM, N_SIM_SLOT, DC, CTRL_DL, CTRL_UL, POOL, POOL_HOY, STRIDE,
                 pilotos, datos, offset, valores_piloto, Constelacion)
from trama_slot import prbs9

SEM = {"DL": 0x1FF, "UL": 0x0A5}
IDX_PRE = [k for k in range(26, 487) if k % 2 == 0 and k != DC and k not in CTRL_DL + CTRL_UL]   # v3: el preambulo tambien anula el control de ambas direcciones
AMP_CTRL = np.sqrt(2)
CTRL = {"DL": CTRL_DL, "UL": CTRL_UL}
OTRA = {"DL": "UL", "UL": "DL"}


IDX_PRE_HOY = [k for k in range(26, 487) if k % 2 == 0 and k != DC]   # trama_slot.py:72-73 (incluye #252 y #254)
PRE_HOY = False      # v6: comparacion del hallazgo E13 con la numerologia de campo


def preambulo(d):
    v = np.zeros(FFT, complex)
    idx = IDX_PRE_HOY if PRE_HOY else IDX_PRE
    b = prbs9(len(idx), SEM[d])
    v[idx] = np.sqrt(2) * (2 * np.array(b) - 1.0)
    return v


def bits_control(word):
    """32 bits MSB primero + 1 de relleno -> 11 tripletas (n = 1..11)."""
    if word is None:
        return [(1, 1, 1)] * 11
    bits = [(word >> i) & 1 for i in range(31, -1, -1)] + [0]
    return [tuple(bits[3 * i:3 * i + 3]) for i in range(11)]


MISMA_REJILLA = False      # variante de comparacion: UL usa #254/#255/#257 como el DL


def armar_frame(d, sim_datos, word=None, sim_cab=None, pool=POOL):
    """sim_datos: dict n -> simbolos complejos (len = len(datos(offset(n)))).
    Devuelve lista de 22 vectores de frecuencia (centrados)."""
    tri = bits_control(word)
    v_out = [preambulo(d)]
    for n in range(1, N_SIM_SLOT):
        v = np.zeros(FFT, complex)
        off = offset(n)
        pi = pilotos(off, pool)
        v[pi] = valores_piloto(len(pi))
        di = datos(off, pool)
        if n == 1:
            v[di] = sim_cab if sim_cab is not None else 0
        else:
            v[di] = sim_datos[n]
        bits = tri[n - 1] if n <= 11 else (1, 1, 1)
        propio = CTRL_DL if MISMA_REJILLA else CTRL[d]
        if not MISMA_REJILLA:
            for k in CTRL[OTRA[d]]:
                v[k] = 0
        for k, b in zip(propio, bits):
            v[k] = AMP_CTRL * (1 if b else -1)
        v[DC] = 0
        v_out.append(v)
    return v_out


def a_tiempo(vs, cp=CP):
    out = []
    for v in vs:
        t = np.fft.ifft(np.fft.ifftshift(v)) * np.sqrt(FFT)   # potencia por muestra ~ media |X|^2 * ocupacion
        out.append(np.concatenate([t[-cp:], t]))
    return np.concatenate(out)


def fft_ventana(y, ini):
    return np.fft.fftshift(np.fft.fft(y[ini:ini + FFT])) / np.sqrt(FFT)


def frame_aleatorio(d, mod, rng, word=None):
    cons = Constelacion(mod)
    sd = {}
    for n in range(2, N_SIM_SLOT):
        nsd = len(datos(offset(n)))
        sd[n] = cons.mapear(rng.integers(0, 2, nsd * cons.nb))
    cab = Constelacion("BPSK").mapear(rng.integers(0, 2, len(datos(offset(1)))))
    return armar_frame(d, sd, word, cab), sd


# ── Estimacion de canal ─────────────────────────────────────────────────────
def obs_pilotos(Ys, vs, d, n_list):
    """Observaciones LS (k, H_ls, peso) de pilotos (+ referencia de control)
    de los simbolos n_list; Ys[n] = FFT recibida, vs[n] = vector TX."""
    ks, hs, ws, ns = [], [], [], []
    for n in n_list:
        if n == 0:
            idx = IDX_PRE
        else:
            idx = list(pilotos(offset(n)))
            if n >= 12:
                idx = idx + list(CTRL[d])
        idx = np.array(idx)
        x = vs[n][idx]
        ks.append(idx)
        hs.append(Ys[n][idx] / x)
        ws.append(np.abs(x) ** 2)
        ns.append(np.full(len(idx), n))
    return np.concatenate(ks), np.concatenate(hs), np.concatenate(ws), np.concatenate(ns)


def matriz_retardo(ks, taps):
    return np.exp(-2j * np.pi * np.outer(ks - DC, taps) / FFT)


import os as _os
TAPS_DEF = np.arange(-8, int(_os.environ.get("ESQ_TAPS_MAX", CP + 8)))  # ventana de retardo del suavizado: CP + 8 a cada lado (v6: -8..135 con CP 128)


def suavizar(ks, hs, ws, k_eval, taps=TAPS_DEF, reg=1e-3):
    """LS ponderado en el dominio del retardo: H(k) = sum_l h_l e^{-j2pi(k-256)l/N}."""
    A = matriz_retardo(ks, taps)
    W = ws
    AhW = A.conj().T * W
    G = AhW @ A
    G += reg * np.trace(G).real / len(taps) * np.eye(len(taps))
    h = np.linalg.solve(G, AhW @ hs)
    return matriz_retardo(np.asarray(k_eval), taps) @ h, h


def estimar_canal_propuesto(Ys, vs, d, sfo_fase=None, iter_cpe=2, taps=TAPS_DEF):
    """Todos los pilotos del slot + preambulo par + referencia de control,
    corrigiendo la fase comun (CPE) por simbolo; suavizado en retardo.
    sfo_fase(n, k) -> fase a quitar por deriva de muestreo (conocida del CFO).
    Devuelve H (512) y cpe[n]."""
    n_list = list(range(0, N_SIM_SLOT))
    Yc = dict(Ys)
    k_all = np.arange(FFT)
    if sfo_fase is not None:
        Yc = {n: Ys[n] * np.exp(-1j * sfo_fase(n, k_all)) for n in n_list}
    cpe = np.zeros(N_SIM_SLOT)
    H = None
    for it in range(iter_cpe + 1):
        Yr = {n: Yc[n] * np.exp(-1j * cpe[n]) for n in n_list}
        ks, hs, ws, ns = obs_pilotos(Yr, vs, d, n_list)
        H, _ = suavizar(ks, hs, ws, k_all, taps)
        if it == iter_cpe:
            break
        for n in n_list:
            idx = IDX_PRE if n == 0 else list(pilotos(offset(n))) + (list(CTRL[d]) if n >= 12 else [])
            idx = np.array(idx)
            cpe[n] = np.angle(np.sum(Yc[n][idx] * np.conj(H[idx] * vs[n][idx])))
    return H, cpe


def estimar_canal_hoy(Y, v, n, d):
    """Prueba 16: LS en los pilotos del simbolo + interpolacion lineal (re/im)."""
    idx = list(pilotos(offset(n)))
    if n >= 12:
        idx += list(CTRL[d])
    idx = np.array(sorted(idx))
    Hp = Y[idx] / v[idx]
    k = np.arange(FFT)
    return np.interp(k, idx, Hp.real) + 1j * np.interp(k, idx, Hp.imag)


def snr_residuo(Ys, vs, d, H, cpe, taps=TAPS_DEF):
    """SNR redefinido: residuo de todos los pilotos frente al canal suavizado,
    con correccion por grados de libertad (N_obs / (N_obs - N_param))."""
    ks, hs, ws, ns = obs_pilotos({n: Ys[n] * np.exp(-1j * cpe[n]) for n in Ys}, vs, d, range(1, N_SIM_SLOT))
    e = (hs - H[ks]) * np.sqrt(ws)
    n_obs = len(e) + len(IDX_PRE)
    corr = n_obs / max(n_obs - len(taps) - N_SIM_SLOT, 1)
    sigma2 = np.mean(np.abs(e) ** 2) * corr
    pot = np.mean(np.abs(H[np.array(POOL)]) ** 2)
    return 10 * np.log10(pot / sigma2), sigma2

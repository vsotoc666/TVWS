"""Adaptacion de enlace abstracta (curvas PER AWGN simuladas por sim_mcs.py):
umbrales por MCS + histeresis + OLLA (lazo externo por ACK/NACK del primer
intento, objetivo 10 % BLER) + HARQ Chase (SNR combinada = suma lineal) con
2 reintentos y RTT de 3 ciclos. Metrica: goodput MAC normalizado y BLER del
primer intento. SNR reportada: EWMA de la SNR medida (sigma 0.3 dB) cuantizada
a 1.5 dB (Formato C)."""
import json
import numpy as np
from throughput import bytes_mac_slot, T_CICLO

PER = {}
for f in ("per_awgn_a.json", "per_awgn_b.json"):
    for k, v in json.load(open(f)).items():
        PER[int(k)] = (np.array(v["snr"]), np.log10(np.maximum(np.array(v["per"]), 1e-5)))
U10 = {m: None for m in range(10)}
for f in ("per_awgn_a.json", "per_awgn_b.json"):
    for k, v in json.load(open(f)).items():
        U10[int(k)] = v["u10"]
THR = {m: U10[m] + 0.5 for m in range(10)}   # umbral = PER 10 % AWGN + 0.5 dB (estimacion de canal)
CAP = {m: bytes_mac_slot(m)[0] for m in range(10)}


def per(m, snr):
    s, lp = PER[m]
    if snr <= s[0]:
        return 1.0 if lp[0] > -0.05 else min(1.0, 10 ** (lp[0] + (s[0] - snr) * 1.5))
    if snr >= s[-1]:
        return 10 ** (lp[-1] - (snr - s[-1]) * 2.0)
    return float(10 ** np.interp(snr, s, lp))


def simular(snr_true, h_up, h_down, olla=True, mismatch=0.0, rng=None, d_up=0.5, bler=0.1,
            n=20000, mcs0=4):
    rng = rng or np.random.default_rng(0)
    d_down = d_up * bler / (1 - bler)
    delta = 0.0
    m = mcs0
    ewma = None
    entregado = 0.0
    primeros = errs1 = 0
    rtx = []          # (ciclo_listo, bytes, snrs_lin_acumuladas, intentos)
    perdidos = 0.0
    for t in range(n):
        s = snr_true[t] if hasattr(snr_true, "__len__") else snr_true
        med = s + 0.3 * rng.standard_normal()
        med = np.round((med + 3) / 1.5) * 1.5 - 3          # cuantizacion del Formato C
        ewma = med if ewma is None else ewma + (med - ewma) / 8
        eff = ewma - (delta if olla else 0.0)
        # seleccion con histeresis
        if m < 9 and eff >= THR[m + 1] + h_up:
            m += 1
            while m < 9 and eff >= THR[m + 1] + h_up:
                m += 1
        elif m > 0 and eff < THR[m] - h_down:
            while m > 0 and eff < THR[m] - h_down:
                m -= 1
        cap = CAP[m]
        # reintentos listos primero
        listos = [r for r in rtx if r[0] <= t]
        rtx = [r for r in rtx if r[0] > t]
        usado = 0
        for (_, b, acc, k) in listos:
            if usado + b > cap:
                perdidos += b          # no cabe a este MCS: se descarta
                continue
            usado += b
            acc2 = acc + 10 ** ((s - mismatch) / 10)
            if rng.random() > per(m, 10 * np.log10(acc2)):
                entregado += b
            elif k < 3:
                rtx.append((t + 3, b, acc2, k + 1))
            else:
                perdidos += b
        nuevo = cap - usado
        if nuevo > 0:
            p = per(m, s - mismatch)
            nframes = max(1, int(np.ceil(nuevo / 1500)))
            bf = nuevo / nframes
            for _ in range(nframes):
                primeros += 1
                ok = rng.random() > p
                if ok:
                    entregado += bf
                    delta -= d_down
                else:
                    errs1 += 1
                    delta += d_up
                    rtx.append((t + 3, bf, 10 ** ((s - mismatch) / 10), 2))
                delta = min(10.0, max(-3.0, delta))
    return entregado * 8 / (n * T_CICLO) / 1e6, errs1 / max(primeros, 1), perdidos * 8 / (n * T_CICLO) / 1e6


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    pol = {"umbral solo (sin OLLA, 0/0)": (0, 0, False), "propuesta +2/-1 + OLLA": (2, 1, True),
           "+1/0 + OLLA": (1, 0, True), "+0.5/-0.5 + OLLA": (0.5, 0.5, True)}
    print("Goodput MAC HD por direccion (Mbit/s) / BLER 1er intento / descartado (Mbit/s)")
    for etiqueta, kw in (("SNR 39 dB (4 km, 600 MHz)", {"snr_true": 39.0}), ("SNR 28 dB (reserva fading, 698 MHz)", {"snr_true": 28.0}),
                         ("SNR 21 dB", {"snr_true": 21.0}), ("SNR 15 dB", {"snr_true": 15.0}), ("SNR 8 dB", {"snr_true": 8.0}),
                         ("SNR 21 dB + desajuste 2 dB", {"snr_true": 21.0, "mismatch": 2.0}),
                         ("SNR 15 dB + desajuste 2 dB", {"snr_true": 15.0, "mismatch": 2.0})):
        fila = []
        for nombre, (hu, hd, ol) in pol.items():
            g, b, p = simular(h_up=hu, h_down=hd, olla=ol, rng=np.random.default_rng(3), n=8000, **kw)
            fila.append(f"{g:5.2f}/{b:.2f}/{p:.2f}")
        print(f"{etiqueta:38s} " + " | ".join(fila), flush=True)
    # SNR variable: AR(1) en dB, media 18, sigma 3 dB, tiempo de correlacion ~1 s (232 ciclos)
    n = 8000
    a = np.exp(-1 / 232)
    x = np.zeros(n)
    for t in range(1, n):
        x[t] = a * x[t - 1] + np.sqrt(1 - a * a) * 3 * rng.standard_normal()
    fila = []
    for nombre, (hu, hd, ol) in pol.items():
        g, b, p = simular(18 + x, h_up=hu, h_down=hd, olla=ol, rng=np.random.default_rng(3), n=n)
        fila.append(f"{g:5.2f}/{b:.2f}/{p:.2f}")
    print(f"{'SNR variable 18+-3 dB, ~1 s':38s} " + " | ".join(fila))
    print("columnas:", " | ".join(pol))

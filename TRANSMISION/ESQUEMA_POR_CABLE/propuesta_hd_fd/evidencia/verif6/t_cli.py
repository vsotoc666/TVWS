"""Full-duplex de banco (4a-4): profundidad de SIC digital y decodificacion
del control protegido en el Gateway (recibe UL mientras transmite DL).

Modelo (6.144 MSPS; el ADC real va a 18.432 MSPS, +4.8 dB de ganancia de
procesado que aqui NO se cuenta: conservador):
- TX propio y remoto: ruido de fase 0.13 deg rms (AD9361, 800 MHz), imagen IQ
  a -50 dB, EVM aditiva -40.5 dB en banda (EVM total ~ -40 dB), fuga de
  portadora -32 dBc (TX con 40 dB de atenuacion, datasheet).
- Canal SI: FIR de 4 taps (0..4 muestras), CFO SI 3 Hz, retardo grueso conocido.
- Deseado: plano, CFO 0.08 subportadoras, desfase DL/UL de 11 simbolos + Delta.
- RX: ruido de fase propio independiente 0.13 deg, imagen IQ -54 dB (0.2 %/0.2 deg),
  ADC 12 bits con recorte a 12 dB sobre el rms total.
SIC: H_SI estimado en la rejilla propia (FFT sin desrotar), LS + suavizado
en retardo (taps -4..12) promediando M tramas, CPE de la SI por simbolo propio,
tono de fuga DC estimado y restado. Dos variantes:
  td: reconstruccion en el tiempo (conv(x_propio, h_SI) por segmento) y resta.
  fd: resta por ventana suponiendo un simbolo propio ciclico en la ventana.
"""
import sys
import numpy as np
from phy import FFT, CP, LSIM, N_SIM_SLOT, DC, CTRL_DL, CTRL_UL, datos, offset, pilotos
import trama
from trama import frame_aleatorio, a_tiempo, fft_ventana, suavizar, CTRL, bits_control, matriz_retardo
from sim_canal import ruido_fase
from SDR.inband_control import InbandPacketBuilder, crc16

P_SIM = 23
P_S = P_SIM * LSIM          # 13248
OFF_UL = 11 * LSIM          # 6336
PROPIO, DESEADO = "UL", "DL"
OFF_DES = P_S - OFF_UL
TAPS_SI = np.arange(-4, 13)
SIGNO_RAMPA = 1
INFO = {}
TONO_CON_CPE = True
EPS_CFO = 0.08
OCUP = np.zeros(FFT, bool)
OCUP[26:487] = True
OCUP[DC] = False


def ruido_banda(n, pot, rng):
    w = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) * np.sqrt(pot / 2)
    W = np.fft.fftshift(np.fft.fft(w))
    # mascara de banda ocupada a escala de la FFT larga
    f = (np.arange(n) - n // 2) / n * FFT + DC
    W[(f < 26) | (f > 486)] = 0
    out = np.fft.ifft(np.fft.ifftshift(W))
    return out * np.sqrt(pot / max(np.mean(np.abs(out) ** 2), 1e-30))


def tx_impar(x, rng, evm_db=-40.5, pn_deg=0.13, irr_db=50, leak_dbc=-32, mascara=None, hab=None):
    """v5: la EVM (ruido de TX) solo existe donde hay senal (mascara); la fuga de portadora existe
    mientras el TX este habilitado, que en esta simulacion es todo el intervalo (manda ceros fuera de las tramas)."""
    if mascara is None:
        mascara = np.ones(len(x), bool)
    p = np.mean(np.abs(x[mascara]) ** 2)
    y = x * np.exp(1j * ruido_fase(len(x), pn_deg, rng=rng))
    beta = 10 ** (-irr_db / 20) * np.exp(1j * rng.uniform(0, 2 * np.pi))
    y = y + beta * np.conj(y)
    if evm_db is not None:
        y = y + ruido_banda(len(y), p * 10 ** (evm_db / 10), rng) * mascara
    if leak_dbc is not None:
        y = y + np.sqrt(p * 10 ** (leak_dbc / 10)) * np.exp(1j * rng.uniform(0, 2 * np.pi)) * (1 if hab is None else hab)
    return y


def construir(d, n_frames, mod, rng, words):
    vs_l, x = [], []
    for f in range(n_frames):
        vs, _ = frame_aleatorio(d, mod, rng, word=words[f] if words else None)
        vs_l.append(vs)
        x.append(np.concatenate([a_tiempo(vs), np.zeros(LSIM, complex)]))
    return vs_l, np.concatenate(x)


def correr(sir_in_db, snr_db=39.0, delta=0, F=10, M=6, rng=None, variante="td", sic=True,
           evm_db=-40.5, pn_deg=0.13, adc_bits=12, words_ul=None, mod="64QAM",
           suavizar_cpe=True, shrink=False, solo_datos=False, adapt=False, k_on=10.0, k_sim=1000.0,
           dc_rx_db=None, tono2=False, limpia=False, omitidas=(), deshab=False, corte_err=0, sin_corte=False):
    """sir_in_db: potencia deseada - potencia SI en el puerto RX (negativo = SI mas fuerte)."""
    rng = rng or np.random.default_rng()
    vs_dl, x_dl = construir(PROPIO, F, mod, rng, None)
    for f in omitidas:                 # tramas propias omitidas (bordes de VS1): TX habilitado mandando ceros
        vs_dl[f] = [np.zeros_like(v) for v in vs_dl[f]]
        x_dl[f * P_S:(f + 1) * P_S] = 0
    words_dl = [InbandPacketBuilder.build_format_b(f % 4, 20, 1, 0, 0) for f in range(F)]
    vs_ul, x_ul = construir(DESEADO, F + 1, mod, rng, words_ul)
    N = F * P_S + 2 * P_S
    # --- TX propio (DL) -> canal SI
    xo = np.zeros(N, complex)
    xo[:len(x_dl)] = x_dl
    m_o = np.zeros(N, bool)
    for f in range(F):
        if f not in omitidas:
            m_o[f * P_S:f * P_S + N_SIM_SLOT * LSIM] = True
    hab = np.ones(N)
    hab_r = np.ones(N)
    if deshab and omitidas:
        a_, b_ = min(omitidas) * P_S, (max(omitidas) + 1) * P_S
        hab[a_:b_] = 0
        if not sin_corte:
            hab_r[a_ + corte_err:b_ + corte_err] = 0
    xo_imp = tx_impar(xo, rng, evm_db=evm_db, pn_deg=pn_deg, mascara=m_o, hab=hab)
    h_si = np.array([1.0, 0.45 * np.exp(1j * 1.3), 0.2 * np.exp(-1j * 0.4), 0, 0.08 * np.exp(1j * 2.2)])
    h_si = h_si / np.linalg.norm(h_si) * np.exp(1j * rng.uniform(0, 2 * np.pi))
    si = np.convolve(xo_imp, h_si)[:N]
    t = np.arange(N)
    si *= np.exp(2j * np.pi * (3.0 / 12e3) * t / FFT)
    # --- deseado (UL): trama f empieza en f*P_S + OFF_UL + delta (trama -1 incluida)
    xd = np.zeros(N, complex)
    ini0 = OFF_DES + delta - P_S
    seg = x_ul
    a = max(0, ini0)
    xd[a:a + len(seg) - (a - ini0)] = seg[a - ini0:a - ini0 + N - a][:N - a]
    eps = EPS_CFO
    d_imp = tx_impar(xd, rng, evm_db=evm_db, pn_deg=pn_deg, mascara=np.abs(xd) > 0) * np.exp(1j * (2 * np.pi * eps * t / FFT + rng.uniform(0, 6.28)))
    if limpia:
        d_imp[:P_S] = 0
    d_ref = d_imp      # deseado tal como llega (con sus imperfecciones de TX, que tambien existen en HD)
    p_d = np.mean(np.abs(x_ul) ** 2)
    g_si = np.sqrt(p_d * 10 ** (-sir_in_db / 10) / np.mean(np.abs(si[:F * P_S]) ** 2))
    si *= g_si
    ruido = np.sqrt(p_d * 10 ** (-snr_db / 10) / 2) * (rng.standard_normal(N) + 1j * rng.standard_normal(N))
    # --- RX: ruido de fase propio + IQ + ADC
    phi_rx = ruido_fase(N, pn_deg, rng=rng)
    beta_rx = 10 ** (-54 / 20) * np.exp(1j * rng.uniform(0, 6.28))
    dc_rx = (np.sqrt(p_d * 10 ** (dc_rx_db / 10)) * np.exp(1j * rng.uniform(0, 6.28))) if dc_rx_db is not None else 0

    def rx(z, cuantizar=True):
        z = z * np.exp(1j * phi_rx)
        z = z + beta_rx * np.conj(z)
        if dc_rx_db is not None and cuantizar:
            z = z + dc_rx
        if cuantizar and adc_bits:
            clip = 10 ** (12 / 20) * np.sqrt(np.mean(np.abs(z) ** 2))
            q = 2 * clip / 2 ** adc_bits
            z = np.clip(np.round(z.real / q) * q, -clip, clip) + 1j * np.clip(np.round(z.imag / q) * q, -clip, clip)
        return z

    y = rx(si + d_imp + ruido)
    # --- estimacion de H_SI en la rejilla propia
    ks_l, hs_l, ws_l = [], [], []
    leak = []
    cpe_si = {}

    def ventanas_propias(f):
        for n in range(N_SIM_SLOT):
            yield n, f * P_S + n * LSIM + CP

    def ventanas_est(f):
        for n, ini in ventanas_propias(f):
            if solo_datos and n < 2:
                continue
            yield n, ini

    def k_est(X, n):
        if solo_datos:
            return np.array(datos(offset(n)))
        return np.nonzero(np.abs(X) > 0)[0]

    for f in range(M):
        for n, ini in ventanas_est(f):
            Y = fft_ventana(y, ini)
            X = vs_dl[f][n]
            k = k_est(X, n)
            ks_l.append(k)
            hs_l.append(Y[k] / X[k])
            ws_l.append(np.abs(X[k]) ** 2)
            leak.append(Y[DC])
    ks, hs, ws = np.concatenate(ks_l), np.concatenate(hs_l), np.concatenate(ws_l)
    kk = np.arange(FFT)
    H_si, h_taps = suavizar(ks, hs, ws, kk, TAPS_SI)
    # SIC adaptativa: SNR de estimacion de la SI en la primera pasada (sin CPE, insesgada)
    modo_sic = "cpe_simbolo"
    if adapt:
        A0 = matriz_retardo(ks, TAPS_SI)
        var0 = np.mean(ws * np.abs(hs - A0 @ h_taps) ** 2) / np.sum(ws)
        L = len(TAPS_SI)
        rho = (np.sum(np.abs(h_taps) ** 2) - L * var0) / (L * var0)
        INFO["rho_db"] = float(10 * np.log10(max(rho, 1e-6)))
        modo_sic = "off" if rho < k_on else ("cpe_trama" if rho < k_sim else "cpe_simbolo")
        INFO["modo_sic"] = modo_sic
        if modo_sic == "off":
            sic = False
    # refinar con CPE por simbolo (2 pasadas)
    for _ in range(2 if modo_sic == "cpe_simbolo" else 0):
        hs2, i0 = [], 0
        for f in range(M):
            for n, ini in ventanas_est(f):
                k = ks_l[i0]
                c = np.angle(np.sum(hs_l[i0] * np.conj(H_si[k]) * ws_l[i0]))
                hs2.append(hs_l[i0] * np.exp(-1j * c))
                i0 += 1
        H_si, h_taps = suavizar(ks, np.concatenate(hs2), ws, kk, TAPS_SI)
    if shrink:
        # contraccion por tap (James-Stein): el error de LS por tap ~ sigma2_obs / sum(ws)
        A = matriz_retardo(ks, TAPS_SI)
        res = np.concatenate(hs2) - A @ h_taps
        sig2 = np.mean(ws * np.abs(res) ** 2)
        var_tap = sig2 / np.sum(ws)
        g = np.maximum(0.0, 1 - 2 * var_tap / np.maximum(np.abs(h_taps) ** 2, 1e-30))
        h_taps = h_taps * g
        H_si = matriz_retardo(kk, TAPS_SI) @ h_taps
        INFO["p_si_est"] = float(np.sum(np.abs(h_taps) ** 2))
        INFO["var_tap"] = float(var_tap)
    tono = np.mean(leak) / np.sqrt(FFT)   # Y[DC] = c*sqrt(N) para un DC constante c
    # --- CPE de la SI por simbolo propio, suavizada por trama (ajuste lineal)
    def cpe_si(f):
        cs = []
        for n, ini in ventanas_propias(f):
            Y = fft_ventana(y, ini)
            X = vs_dl[f][n]
            k = np.nonzero(np.abs(X) > 0)[0]
            cs.append(np.angle(np.sum(Y[k] * np.conj(H_si[k] * X[k]))))
        cs = np.unwrap(np.array(cs))
        if modo_sic == "cpe_trama":
            Ys = [fft_ventana(y, ini) for n, ini in ventanas_propias(f)]
            acc = sum(np.sum(Yv[np.abs(vs_dl[f][n]) > 0] * np.conj(H_si * vs_dl[f][n])[np.abs(vs_dl[f][n]) > 0])
                      for n, Yv in enumerate(Ys))
            return np.full(len(cs), np.angle(acc))
        nn = np.arange(len(cs))
        if suavizar_cpe:
            p = np.polyfit(nn, cs, 1)
            cs = np.polyval(p, nn)
        return cs
    cpes = {}
    for f in range(F):
        if f in omitidas:              # sin senal propia: se mantiene la ultima CPE
            ult = cpes[f - 1][-1] if f > 0 else 0.0
            cpes[f] = np.full(N_SIM_SLOT, ult)
        else:
            cpes[f] = cpe_si(f)
    # v3: el tono de fuga de portadora propio sigue la misma fase que la SI (LO TX vs LO RX):
    # se estima en el marco derrotado por la CPE de la SI y se reconstruye por simbolo.
    tono_b = 0
    if TONO_CON_CPE:
        fr = [0] if limpia else range(M)
        zs, es = [], []
        for f in fr:
            if f in omitidas:
                continue
            for n, ini in ventanas_propias(f):
                zs.append(fft_ventana(y, ini)[DC] / np.sqrt(FFT)); es.append(np.exp(1j * cpes[f][n]))
        zs, es = np.array(zs), np.array(es)
        if tono2 and not limpia:
            Am = np.stack([es, np.ones_like(es)], axis=1)
            sol, *_ = np.linalg.lstsq(Am, zs, rcond=None)
            tono_c, tono_b = sol[0], sol[1]
        else:
            tono_c = np.mean(zs * np.conj(es))
    # --- SIC
    r = y.copy()
    if sic and variante == "td":
        s_hat = np.zeros(N, complex)
        full = np.convolve(xo, h_taps)
        sh = -TAPS_SI[0]
        s_full = full[sh:sh + N]
        # v5: se reconstruye sobre TODO el intervalo con el TX habilitado (tambien despues de F*P_S y
        # en tramas omitidas): la fuga de portadora no depende de que haya trama. CPE fuera de las
        # tramas: la ultima conocida.
        for a0 in range(0, N, LSIM):
            f, n = divmod(a0, P_S)
            n //= LSIM
            c = cpes[f][min(n, N_SIM_SLOT - 1)] if f < F else cpes[F - 1][-1]
            s_hat[a0:a0 + LSIM] = s_full[a0:a0 + LSIM] * np.exp(1j * c)
            if TONO_CON_CPE:
                s_hat[a0:a0 + LSIM] += tono_c * np.exp(1j * c) * hab_r[a0:a0 + LSIM]
        r = r - s_hat - (tono_b if TONO_CON_CPE else tono)
    # --- demodulacion del deseado (rejilla UL)
    yd_ref = rx(d_ref, cuantizar=False)
    err_dat, pot_dat, err_ctl, pot_ctl = [], [], [], []
    ctl_ok, ctl_tot = 0, 0
    PT = {}
    INFO['fallos_f']=[]
    ci = np.array(CTRL[DESEADO])
    for f in range(M, F):
        ini_f = f * P_S + OFF_DES + delta
        Yc = {}
        for n in range(1, N_SIM_SLOT):
            ini = ini_f + n * LSIM + CP - 4
            if ini + FFT > N:
                break
            seg_r = r[ini:ini + FFT]
            if sic and variante == "fd":
                q = int(round((ini - CP) / LSIM))        # indice global de simbolo propio
                fo, no = divmod(q, P_SIM)
                tau = ini - (fo * P_S + no * LSIM + CP)
                X = vs_dl[fo][no] if (fo < F and no < N_SIM_SLOT) else np.zeros(FFT)
                c = cpes[fo][min(no, N_SIM_SLOT - 1)] if fo < F else 0
                S = H_si * X * np.exp(SIGNO_RAMPA * 2j * np.pi * (kk - DC) * tau / FFT) * np.exp(1j * c)
                seg_r = y[ini:ini + FFT] - np.fft.ifft(np.fft.ifftshift(S)) * np.sqrt(FFT) - tono
            tt = np.arange(ini, ini + FFT)
            der = np.exp(-2j * np.pi * eps * tt / FFT)
            Y = np.fft.fftshift(np.fft.fft(seg_r * der)) / np.sqrt(FFT)
            D = np.fft.fftshift(np.fft.fft(yd_ref[ini:ini + FFT] * der)) / np.sqrt(FFT)
            di = np.array(datos(offset(n)))
            e = Y - D
            err_dat.append(np.abs(e[di]) ** 2)
            pot_dat.append(np.abs(D[di]) ** 2)
            err_ctl.append(np.abs(e[ci]) ** 2)
            pot_ctl.append(np.abs(D[ci]) ** 2)
            PT.setdefault(f, [[], []]); PT[f][0].append(np.abs(e[ci]) ** 2); PT[f][1].append(np.abs(D[ci]) ** 2)
            Yc[n] = Y[ci]
        if words_ul is not None and len(Yc) == N_SIM_SLOT - 1:
            Href = np.mean([Yc[n] for n in range(12, N_SIM_SLOT)], axis=0) / np.sqrt(2)
            bits = []
            for n in range(1, 12):
                bits += [int(v > 0) for v in np.real(Yc[n] * np.conj(Href))]
            w = 0
            for bt in bits[:32]:
                w = (w << 1) | bt
            ok = ((w >> 16) & 0xFFFF) == crc16((w & 0xFFFF).to_bytes(2, "big")) and w == words_ul[f + 1]
            ctl_ok += int(ok)
            if not ok: INFO['fallos_f'].append(f)
            ctl_tot += 1
    INFO['ctl_por_trama'] = {f: float(10 * np.log10(np.mean(np.concatenate(v[1])) / np.mean(np.concatenate(v[0])))) for f, v in PT.items()}
    sinr_dat = 10 * np.log10(np.mean(np.concatenate(pot_dat)) / np.mean(np.concatenate(err_dat)))
    sinr_ctl = 10 * np.log10(np.mean(np.concatenate(pot_ctl)) / np.mean(np.concatenate(err_ctl)))
    return {"sinr_dat": sinr_dat, "sinr_ctl": sinr_ctl, "ctl_ok": ctl_ok, "ctl_tot": ctl_tot}


if __name__ == "__main__":
    rng = np.random.default_rng(4)
    print("SINR (dB) del UL en el Gateway; SIC td, alineado (Delta=0)")
    print("SIR_in | SNR=60: sinSIC  SIC_dat SIC_ctl prof.SIC | SNR=39: SIC_dat SIC_ctl")
    for sir in (0, -10, -20, -30, -40, -50, -60):
        a = correr(sir, snr_db=80, rng=rng, sic=False)
        b = correr(sir, snr_db=80, rng=rng)
        c = correr(sir, snr_db=39, rng=rng)
        prof = b['sinr_dat'] - a['sinr_dat']
        print(f"{sir:6d} | {a['sinr_dat']:7.1f} {b['sinr_dat']:7.1f} {b['sinr_ctl']:7.1f} {prof:7.1f}  | {c['sinr_dat']:7.1f} {c['sinr_ctl']:7.1f}", flush=True)

"""v6: full-duplex de banco (4a-4) con la numerologia de campo (CP 1/4, 20 simbolos de 640 muestras).

Trama FD = 20 simbolos + 430 muestras de guarda = 13230 muestras = medio ciclo de 26460.
Geometria "gap_comun" (la propuesta): la guarda de 430 muestras ocupa el MISMO intervalo absoluto en
las dos direcciones, [k*P_S + 12800, (k+1)*P_S). El DL k ocupa los simbolos absolutos 0..19 de la
trama k (igual que el slot DL de HD seguido de su guarda). El UL k empieza en el simbolo absoluto S0=10
de la trama k: n = 0..9 en la trama k, guarda, n = 10..19 en la trama k+1. Asi los simbolos propios y
los deseados quedan alineados (Delta = 0) en los dos nodos.
Geometria "contigua" (solo para comparar): UL de 20 simbolos contiguos desde k*P_S + 6615; la rejilla
del deseado queda corrida 215 muestras (o 215 + 430) respecto de la propia.

Un solo archivo para los dos lados: lado "gw" (propio DL, deseado UL) o "cli" (propio UL, deseado DL).
Modelo de imperfecciones identico al de la v5 (sim_fd.py): PN 0.13 grados, imagen IQ -50 dB TX / -54 dB RX,
EVM TX -40.5 dB solo donde hay senal, fuga de portadora -32 dBc mientras el TX este habilitado, canal SI
de 5 taps con CFO 3 Hz, ADC de 12 bits. SIC: Hsi por LS + suavizado en retardo (17 taps) sobre todos
los bins propios de M tramas, SIC adaptativa por rho, CPE de la SI por trama o por simbolo, tono de
fuga de 2 componentes, reconstruccion en el tiempo sobre todo el intervalo con el TX habilitado.
M5 (ronda 6): el TX propio transmite F+1 tramas (0..F), una mas alla de la ultima trama deseada que se
decodifica (f = M..F-1), asi la ultima trama deseada tiene la misma SI que las demas.
"""
import numpy as np
from phy import FFT, CP, LSIM, N_SIM_SLOT, DC, TRAMA_FD, datos, offset, pilotos
import trama
from trama import frame_aleatorio, fft_ventana, suavizar, CTRL, matriz_retardo
from sim_canal import ruido_fase
from SDR.inband_control import crc16

assert CP == 128 and N_SIM_SLOT == 20, "sim_fd6 es para CP 1/4 (ESQ_CP=14)"
P_S = TRAMA_FD          # 13230
S0 = 10
GEOM = "gap_comun"
TAPS_SI = np.arange(-4, 13)
EPS_CFO = 0.12
FORZAR_MODO = None
FORZAR_SIN_CPE = False   # v10: fuerza el respaldo (primera trama tras un reinicio de la CPE)
B_DESCONOCIDO = False    # v10: b no medido (estres)
DC_EN_OFF = True        # v10: red del bin DC tambien con la SIC apagada (M3a)
W_CPE = 20             # v9: tramas propias para la pendiente de la CPE
SI_CFO_HZ = 3.0          # v8: CFO relativo LO TX / LO RX visto por la SI (antes fijo en 3 Hz)
ADC_FIJO = True          # v8: fondo de escala del ADC fijo (punto de operacion FD), no el RMS global
INFO = {}
# v14 (opcion S): VS1 con el TX deshabilitado; al volver (trama SALTO_F) la SI salta de fase (theta) y la fuga
# puede cambiar de amplitud/fase (recalibracion). REEST_TONO: el tono a se re-estima solo con tramas desde SALTO_F.
REEST_H = 0
CRECIENTE = False   # v16: ventana de 1 a REEST_H tramas propias con senal desde T_on
CPE_T = False   # verif16: ajuste lineal de la CPE en el tiempo real del simbolo (UL con guarda interna)
PEND = {}
TX_OFF_INT = None; T_ON = None; SALTO_H = None; RHO_CPE = False; RAMPA = False; SOLO_ON = False
SALTO_F = None; SALTO_THETA = 0.0; SALTO_LEAK_DB = 0.0; SALTO_LEAK_PHI = 0.0; REEST_TONO = False; SALTO_T0 = [None]


def ini_simbolo(d, k, n):
    """Primera muestra (inicio del CP) del simbolo n de la trama k de la direccion d."""
    if d == "DL" or GEOM == "hd":      # v8: "hd" = slot UL alineado a la trama (ciclo HD real)
        return k * P_S + n * LSIM
    if GEOM == "gap_comun":
        m = S0 + n
        return (k + m // N_SIM_SLOT) * P_S + (m % N_SIM_SLOT) * LSIM
    return k * P_S + P_S // 2 + n * LSIM


def simbolo_t(v):
    t = np.fft.ifft(np.fft.ifftshift(v)) * np.sqrt(FFT)
    return np.concatenate([t[-CP:], t])


def ruido_banda(n, pot, rng):
    w = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) * np.sqrt(pot / 2)
    W = np.fft.fftshift(np.fft.fft(w))
    f = (np.arange(n) - n // 2) / n * FFT + DC
    W[(f < 26) | (f > 486)] = 0
    out = np.fft.ifft(np.fft.ifftshift(W))
    return out * np.sqrt(pot / max(np.mean(np.abs(out) ** 2), 1e-30))


def tx_impar(x, rng, mascara, tx_on, evm_db=-40.5, pn_deg=0.13, irr_db=50, leak_dbc=-32):
    p = np.mean(np.abs(x[mascara]) ** 2)
    y = x * np.exp(1j * ruido_fase(len(x), pn_deg, rng=rng))
    beta = 10 ** (-irr_db / 20) * np.exp(1j * rng.uniform(0, 2 * np.pi))
    y = y + beta * np.conj(y)
    if evm_db is not None:
        y = y + ruido_banda(len(y), p * 10 ** (evm_db / 10), rng) * mascara
    if leak_dbc is not None:
        g = np.ones(len(y), complex)
        if SALTO_F is not None and SALTO_T0[0] is not None:
            g[SALTO_T0[0]:] = 10 ** (SALTO_LEAK_DB / 20) * np.exp(1j * SALTO_LEAK_PHI)
        y = y + np.sqrt(p * 10 ** (leak_dbc / 10)) * np.exp(1j * rng.uniform(0, 2 * np.pi)) * tx_on * g
    return y


def construir(d, frames, mod, rng, N, words=None, omitidas=(), delta=0):
    vs_l, x, m = {}, np.zeros(N, complex), np.zeros(N, bool)
    for f in frames:
        w = words[f + 1] if words is not None else None
        vs, _ = frame_aleatorio(d, mod, rng, word=w)
        if f in omitidas:
            vs = [np.zeros_like(v) for v in vs]
        vs_l[f] = vs
        if f in omitidas:
            continue
        for n in range(N_SIM_SLOT):
            a = ini_simbolo(d, f, n) + delta
            s = simbolo_t(vs[n])
            lo, hi = max(a, 0), min(a + LSIM, N)
            if hi > lo:
                x[lo:hi] = s[lo - a:hi - a]
                m[lo:hi] = True
    return vs_l, x, m


def correr(sir_in_db, lado="gw", snr_db=39.0, delta=0, F=60, M=20, rng=None, sic=True, adapt=True,
           evm_db=-40.5, pn_deg=0.13, adc_bits=12, words=None, mod="64QAM", k_on=10.0, k_sim=30.0,
           dc_rx_db=None, tono2=True, limpia=False, omitidas=(), deshab=False, corte_err=0, sin_corte=False,
           seguir_dc=False, k_dc=20, act_dc=1, sin_tono_hueco=False, omit_des=(), dc_est="media"):
    """sir_in_db: potencia deseada - potencia SI en el puerto RX, ambas medidas mientras transmiten.
    words: F+2 palabras de control del deseado (trama f usa words[f+1]), o None.
    omitidas: tramas propias sin senal (TX habilitado mandando ceros, salvo deshab=True)."""
    rng = rng or np.random.default_rng()
    propio, deseado = ("DL", "UL") if lado == "gw" else ("UL", "DL")
    N = (F + 2) * P_S
    SALTO_T0[0] = (T_ON if T_ON is not None else ini_simbolo(propio, SALTO_F, 0)) if SALTO_F is not None else None
    vs_o, xo, m_o = construir(propio, range(F + 1), mod, rng, N, omitidas=omitidas)
    vs_d, xd, m_d = construir(deseado, range(-1, F + 1), mod, rng, N, words=words, delta=delta, omitidas=omit_des)
    tx_on = np.ones(N)
    if deshab:                       # TX deshabilitado en las tramas omitidas (sin fuga)
        for f in omitidas:
            tx_on[ini_simbolo(propio, f, 0):ini_simbolo(propio, f, 0) + P_S] = 0
    if TX_OFF_INT is not None:
        tx_on[:] = 1; tx_on[TX_OFF_INT[0]:TX_OFF_INT[1]] = 0
    xo_imp = tx_impar(xo, rng, m_o, tx_on, evm_db=evm_db, pn_deg=pn_deg)
    h_si = np.array([1.0, 0.45 * np.exp(1j * 1.3), 0.2 * np.exp(-1j * 0.4), 0, 0.08 * np.exp(1j * 2.2)])
    h_si = h_si / np.linalg.norm(h_si) * np.exp(1j * rng.uniform(0, 2 * np.pi))
    si = np.convolve(xo_imp, h_si)[:N]
    if SALTO_H is not None and SALTO_F is not None:
        g_db, dly = SALTO_H
        h2 = np.concatenate([np.zeros(dly, complex), h_si]) * 10 ** (g_db / 20)
        si2 = np.convolve(xo_imp, h2)[:N]; t0_ = SALTO_T0[0]; si[t0_:] = si2[t0_:]
    t = np.arange(N)
    si *= np.exp(2j * np.pi * (SI_CFO_HZ / 12e3) * t / FFT)
    if SALTO_F is not None:
        si[SALTO_T0[0]:] *= np.exp(1j * SALTO_THETA)
    eps = EPS_CFO
    d_imp = tx_impar(xd, rng, m_d, m_d.astype(float), evm_db=evm_db, pn_deg=pn_deg) \
        * np.exp(1j * (2 * np.pi * eps * t / FFT + rng.uniform(0, 6.28)))
    if limpia:
        d_imp[:P_S] = 0
    p_d = np.mean(np.abs(xd[m_d]) ** 2)
    m_ref = m_o.copy()
    if SALTO_F is not None: m_ref[SALTO_T0[0]:] = False
    si *= np.sqrt(p_d * 10 ** (-sir_in_db / 10) / np.mean(np.abs(si[m_ref]) ** 2))
    ruido = np.sqrt(p_d * 10 ** (-snr_db / 10) / 2) * (rng.standard_normal(N) + 1j * rng.standard_normal(N))
    phi_rx = ruido_fase(N, pn_deg, rng=rng)
    beta_rx = 10 ** (-54 / 20) * np.exp(1j * rng.uniform(0, 6.28))
    p_si_on = np.mean(np.abs(si[m_ref]) ** 2)
    p_fs = p_si_on + p_d + p_d * 10 ** (-snr_db / 10)     # punto de operacion FD (ganancia RX fija)
    dc_rx = (np.sqrt(p_d * 10 ** (dc_rx_db / 10)) * np.exp(1j * rng.uniform(0, 6.28))) if dc_rx_db is not None else 0

    def rx(z, cuantizar=True):
        z = z * np.exp(1j * phi_rx)
        z = z + beta_rx * np.conj(z)
        if cuantizar:
            z = z + dc_rx
            if adc_bits:
                clip = 10 ** (12 / 20) * np.sqrt(p_fs if ADC_FIJO else np.mean(np.abs(z) ** 2))
                q = 2 * clip / 2 ** adc_bits
                z = np.clip(np.round(z.real / q) * q, -clip, clip) + 1j * np.clip(np.round(z.imag / q) * q, -clip, clip)
        return z

    y = rx(si + d_imp + ruido)

    def ventanas(f):
        for n in range(N_SIM_SLOT):
            yield n, ini_simbolo(propio, f, n) + CP

    est = [f for f in range(M) if f not in omitidas]
    ks_l, hs_l, ws_l = [], [], []
    for f in est:
        for n, ini in ventanas(f):
            Y = fft_ventana(y, ini)
            X = vs_o[f][n]
            k = np.nonzero(np.abs(X) > 0)[0]
            ks_l.append(k); hs_l.append(Y[k] / X[k]); ws_l.append(np.abs(X[k]) ** 2)
    ks, hs, ws = np.concatenate(ks_l), np.concatenate(hs_l), np.concatenate(ws_l)
    kk = np.arange(FFT)
    H_si, h_taps = suavizar(ks, hs, ws, kk, TAPS_SI)
    modo = "cpe_simbolo"
    A0 = matriz_retardo(ks, TAPS_SI)
    var0 = np.mean(ws * np.abs(hs - A0 @ h_taps) ** 2) / np.sum(ws)
    L = len(TAPS_SI)
    rho = (np.sum(np.abs(h_taps) ** 2) - L * var0) / (L * var0)
    INFO["rho_db"] = float(10 * np.log10(max(rho, 1e-6)))
    if RHO_CPE:
        hs2 = []
        for i0 in range(len(ks_l)):
            k = ks_l[i0]; c = np.angle(np.sum(hs_l[i0] * np.conj(H_si[k]) * ws_l[i0])); hs2.append(hs_l[i0] * np.exp(-1j * c))
        Hc, hc = suavizar(ks, np.concatenate(hs2), ws, kk, TAPS_SI)
        for i0 in range(len(ks_l)):
            k = ks_l[i0]; c = np.angle(np.sum(hs_l[i0] * np.conj(Hc[k]) * ws_l[i0])); hs2[i0] = hs_l[i0] * np.exp(-1j * c)
        hcat = np.concatenate(hs2); Hc, hc = suavizar(ks, hcat, ws, kk, TAPS_SI)
        v2 = np.mean(ws * np.abs(hcat - A0 @ hc) ** 2) / np.sum(ws)
        INFO["rho_db"] = float(10 * np.log10(max((np.sum(np.abs(hc) ** 2) - L * v2) / (L * v2), 1e-6)))
    if adapt:
        r_db = INFO["rho_db"]
        modo = "off" if r_db < k_on else ("cpe_trama" if r_db < k_sim else "cpe_simbolo")
        if modo == "off":
            sic = False
    if FORZAR_MODO:                       # v10: modo de SIC forzado (pruebas)
        modo = FORZAR_MODO; sic = modo != "off"
    INFO["modo_sic"] = modo
    for _ in range(2 if modo == "cpe_simbolo" else 0):
        hs2 = []
        for i0 in range(len(ks_l)):
            k = ks_l[i0]
            c = np.angle(np.sum(hs_l[i0] * np.conj(H_si[k]) * ws_l[i0]))
            hs2.append(hs_l[i0] * np.exp(-1j * c))
        H_si, h_taps = suavizar(ks, np.concatenate(hs2), ws, kk, TAPS_SI)
    H_pre, h_pre = H_si, h_taps
    F1 = None
    if REEST_H and SALTO_F is not None:
        # v15 (punto 4): Hsi re-estimada SIEMPRE tras la VS1 con las REEST_H primeras tramas propias con senal desde T_on,
        # con el deseado presente (ruido para la estimacion); dos pasadas con desrotacion de la CPE por simbolo.
        t_on = SALTO_T0[0]
        fs2 = [f for f in range(F + 1) if f not in omitidas and ini_simbolo(propio, f, 0) >= t_on][:REEST_H]
        F1 = fs2[0]
        k2, h2l, w2 = [], [], []
        for f in fs2:
            for n, ini in ventanas(f):
                Y = fft_ventana(y, ini); X = vs_o[f][n]; k = np.nonzero(np.abs(X) > 0)[0]
                k2.append(k); h2l.append(Y[k] / X[k]); w2.append(np.abs(X[k]) ** 2)
        K2, W2 = np.concatenate(k2), np.concatenate(w2)
        H2, hh2 = suavizar(K2, np.concatenate(h2l), W2, kk, TAPS_SI)
        for _ in range(2):
            hs3 = []
            for i0 in range(len(k2)):
                c = np.angle(np.sum(h2l[i0] * np.conj(H2[k2[i0]]) * w2[i0])); hs3.append(h2l[i0] * np.exp(-1j * c))
            H2, hh2 = suavizar(K2, np.concatenate(hs3), W2, kk, TAPS_SI)
    HC, TC = {}, {}
    if CRECIENTE and F1 is not None:
        obs = {}
        tr = [f for f in range(F + 1) if f not in omitidas and f >= F1]
        for f in tr:
            obs[f] = []
            for n, ini in ventanas(f):
                Y = fft_ventana(y, ini); X = vs_o[f][n]; k = np.nonzero(np.abs(X) > 0)[0]
                obs[f].append((k, Y[k] / X[k], np.abs(X[k]) ** 2))
        for i, f in enumerate(tr):
            o_ = [z for g in tr[max(0, i + 1 - REEST_H):i + 1] for z in obs[g]]
            K_ = np.concatenate([z[0] for z in o_]); W_ = np.concatenate([z[2] for z in o_])
            if i == 0:
                Ha, _t = suavizar(K_, np.concatenate([z[1] for z in o_]), W_, kk, TAPS_SI)
            for _ in range(2):      # arranca de la Hsi de la trama anterior (H2 con 1 trama en la primera)
                hh = np.concatenate([z[1] * np.exp(-1j * np.angle(np.sum(z[1] * np.conj(Ha[z[0]]) * z[2]))) for z in o_])
                Ha, _t = suavizar(K_, hh, W_, kk, TAPS_SI)
            HC[f], TC[f] = Ha, _t
    Hf = lambda f: HC[f] if f in HC else (H2 if (F1 is not None and f >= F1) else H_pre)

    def cpe_si(f):
        Ys = [(n, fft_ventana(y, ini)) for n, ini in ventanas(f)]
        if modo == "cpe_trama":
            acc = 0
            for n, Yv in Ys:
                X = vs_o[f][n]; k = np.abs(X) > 0
                acc += np.sum(Yv[k] * np.conj(Hf(f)[k] * X[k]))
            return np.full(N_SIM_SLOT, np.angle(acc))
        cs = []
        for n, Yv in Ys:
            X = vs_o[f][n]; k = np.abs(X) > 0
            cs.append(np.angle(np.sum(Yv[k] * np.conj(Hf(f)[k] * X[k]))))
        cs = np.unwrap(np.array(cs))
        if CPE_T:
            tt = np.array([ini_simbolo(propio, f, n) + CP + FFT / 2 for n in range(N_SIM_SLOT)], float)
            t0 = tt[0]; p = np.polyfit(tt - t0, cs, 1); PEND[f] = p[0]
            return np.polyval(p, tt - t0)
        nn = np.arange(len(cs))
        return np.polyval(np.polyfit(nn, cs, 1), nn)

    cpes = {}
    for f in range(F + 1):
        if f in omitidas:
            cpes[f] = np.full(N_SIM_SLOT, cpes[f - 1][-1] if f > 0 else 0.0)
        else:
            cpes[f] = cpe_si(f)
    zs, es = [], []
    for f in ([0] if limpia else est):
        for n, ini in ventanas(f):
            zs.append(fft_ventana(y, ini)[DC] / np.sqrt(FFT)); es.append(np.exp(1j * cpes[f][n]))
    zs, es = np.array(zs), np.array(es)
    tono_b = 0
    if tono2 and not limpia:
        sol, *_ = np.linalg.lstsq(np.stack([es, np.ones_like(es)], axis=1), zs, rcond=None)
        tono_c, tono_b = sol
    else:
        tono_c = np.mean(zs * np.conj(es))
    r = y.copy()
    if sic:
        # fase de la SI muestra a muestra: CPE del simbolo propio; fuera de los simbolos (guarda, tramas
        # omitidas, antes/despues) la ultima conocida, porque la fuga existe mientras el TX este habilitado
        c_t = np.full(N, np.nan)
        for f in range(F + 1):
            for n in range(N_SIM_SLOT):
                a = ini_simbolo(propio, f, n)
                c_t[a:a + LSIM] = cpes[f][n]
        if RAMPA and modo == 'cpe_simbolo':
            for f in range(F + 1):
                if f in omitidas: continue
                cs = cpes[f]; sl = PEND[f] if (CPE_T and f in PEND) else (cs[-1] - cs[0]) / ((N_SIM_SLOT - 1) * LSIM)
                for n in range(N_SIM_SLOT):
                    a = ini_simbolo(propio, f, n); tc = a + CP + FFT / 2
                    c_t[a:a + LSIM] = cs[n] + sl * (np.arange(a, a + LSIM) - tc)
        val = ~np.isnan(c_t)
        idx = np.maximum.accumulate(np.where(val, np.arange(N), -1))
        c_t = np.where(idx >= 0, c_t[np.maximum(idx, 0)], cpes[0][0])   # relleno hacia adelante
        full = np.convolve(xo, h_taps)
        if F1 is not None:
            full2 = np.convolve(xo, hh2); tt0 = SALTO_T0[0] + TAPS_SI[0]
            full[tt0 - TAPS_SI[0]:] = full2[tt0 - TAPS_SI[0]:]
            for f in sorted(TC):
                lo, hi = ini_simbolo(propio, f, 0), min(ini_simbolo(propio, f + 1, 0), N)
                a_ = max(lo - 64, 0); seg = np.convolve(xo[a_:hi], TC[f])
                full[lo - TAPS_SI[0]:hi - TAPS_SI[0]] = seg[lo - a_ - TAPS_SI[0]:hi - a_ - TAPS_SI[0]]
        sh = -TAPS_SI[0]
        ec = np.exp(1j * c_t)
        tono_t = tono_c * ec
        if deshab and not sin_corte:  # el corte de la reconstruccion del tono, con error de corte_err muestras
            tm = np.ones(N)
            for f in omitidas:
                a = ini_simbolo(propio, f, 0) + corte_err
                tm[max(a, 0):a + P_S] = 0
            tono_t = tono_t * tm
        tono_t = tono_t + tono_b
        if SALTO_F is not None and REEST_TONO:
            for f in range(SALTO_F, F + 1):
                zz, ee = [], []
                for g in range(SALTO_F, f + 1):
                    if SOLO_ON and g in omitidas: continue
                    for n, ini in ventanas(g):
                        zz.append(fft_ventana(y, ini)[DC] / np.sqrt(FFT) - tono_b); ee.append(np.exp(1j * cpes[g][n]))
                if not zz: continue
                a_f = np.mean(np.array(zz) * np.conj(np.array(ee)))
                lo, hi = ini_simbolo(propio, f, 0), min(ini_simbolo(propio, f + 1, 0), N)
                tono_t[lo:hi] = a_f * ec[lo:hi] + tono_b
        if (seguir_dc or sin_tono_hueco) and not deshab:
            # v7 (red de seguridad): en las tramas propias sin senal, a partir de la act_dc-esima consecutiva,
            # el tono (a + b) se mide directamente en el bin DC (nulo en el deseado y en el propio) de cada
            # ventana de simbolo propio y se promedia sobre los ultimos k_dc simbolos (causal, incluye el actual).
            hist, consec = [], 0
            acc_num, w_cpe = 0j, None                      # v9 "larga": pares de todo el hueco
            INFO["dc_activo"] = 0
            INFO["w_cpe_hz"] = []

            def w_de_cpe(f_lim):
                # v9 (R8-7): w de la SI desde la CPE de los simbolos propios con senal anteriores a f_lim
                # (el CFO de la SI es estable). Grueso: pendiente dentro de cada trama; fino: avance de fase
                # entre tramas propias consecutivas, desenvuelto contra el grueso. Ultimas W_CPE tramas propias.
                fs_ = [g for g in range(f_lim) if g not in omitidas][-W_CPE:]
                if not fs_ or FORZAR_SIN_CPE:
                    return None
                gru = [PEND[g] if (CPE_T and g in PEND) else (cpes[g][-1] - cpes[g][0]) / ((N_SIM_SLOT - 1) * LSIM) for g in fs_]
                wg = float(np.mean(gru))
                if len(fs_) < 2:
                    return wg
                tm = lambda g: ini_simbolo(propio, g, N_SIM_SLOT // 2) + CP + FFT / 2
                fm = lambda g: float(np.mean(cpes[g]))
                num, den = 0.0, 0.0
                for g0, g1 in zip(fs_[:-1], fs_[1:]):
                    dt = tm(g1) - tm(g0)
                    dphi = np.angle(np.exp(1j * (fm(g1) - fm(g0) - wg * dt)))
                    num += dt * (wg * dt + dphi); den += dt * dt
                return num / den
            for f in range(F + 1):
                consec = consec + 1 if f in omitidas else 0
                if consec < act_dc:
                    hist = []; acc_num = 0j
                    continue
                if dc_est in ("cpe", "hib") and (consec == act_dc or not INFO["w_cpe_hz"]):
                    w_cpe = w_de_cpe(f - consec + 1)
                    INFO["w_cpe_hz"].append(None if w_cpe is None else w_cpe * 6.144e6 / (2 * np.pi))
                INFO["dc_activo"] += 1
                for n in range(N_SIM_SLOT):
                    a0 = ini_simbolo(propio, f, n)
                    tc = a0 + CP + FFT / 2                       # centro de la ventana FFT
                    hist.append((tc, fft_ventana(y, a0 + CP)[DC] / np.sqrt(FFT)))
                    if len(hist) >= 2 and hist[-1][0] - hist[-2][0] == LSIM:
                        acc_num += hist[-1][1] * np.conj(hist[-2][1])
                    fin = ini_simbolo(propio, f + 1, 0) if n == N_SIM_SLOT - 1 else a0 + LSIM
                    if propio == "UL" and n == 9 and GEOM != "hd":
                        fin = ini_simbolo(propio, f, 10)
                    if sin_tono_hueco:
                        tono_t[a0:fin] = 0
                        continue
                    h = hist[-k_dc:]
                    if dc_est in ("larga", "cpe", "hib"):
                        # v9: w de largo plazo. larga = pares de todo el hueco; cpe = pendiente de la CPE previa;
                        # hib = cpe, refinado con los pares del hueco cuando su coherencia lo justifica.
                        if dc_est == "larga":
                            w = np.angle(acc_num) / LSIM if acc_num != 0 else 0.0
                        else:
                            w = w_cpe if w_cpe is not None else (np.angle(acc_num) / LSIM if acc_num != 0 else 0.0)
                        b0 = tono_b if (dc_est == "hib" and not B_DESCONOCIDO) else 0     # hib: el DC estatico (2.a componente) no gira
                        zc = np.mean([(zz - b0) * np.exp(1j * w * (tc - tt)) for tt, zz in h])
                        tt_m = np.arange(a0, fin)
                        tono_t[a0:fin] = zc * np.exp(1j * w * (tt_m - tc)) + b0
                    elif dc_est == "pend" and len(h) >= 2:   # (solo pares separados un simbolo: LSIM muestras)
                        # v8: media compensada en rotacion. w (rad/muestra) sale de los pares consecutivos de
                        # la ventana, pesados por el tiempo entre ellos; luego cada medida se rota al instante tc
                        # y se promedian; la reconstruccion dentro del simbolo sigue la rampa de fase.
                        pares = [(a, b) for a, b in zip(h[:-1], h[1:]) if b[0] - a[0] == LSIM]
                        num = sum(b[1] * np.conj(a[1]) for a, b in pares) if pares else 1.0
                        w = np.angle(num) / LSIM
                        zc = np.mean([zz * np.exp(1j * w * (tc - tt)) for tt, zz in h])
                        tt_m = np.arange(a0, fin)
                        tono_t[a0:fin] = zc * np.exp(1j * w * (tt_m - tc))
                    else:
                        tono_t[a0:fin] = np.mean([zz for _, zz in h])
        r = r - full[sh:sh + N] * ec - tono_t
    elif seguir_dc and DC_EN_OFF:
        # v10 (M3a): con la SIC apagada se resta igual lo que hay en el bin DC (b estatico + fuga), con la media
        # causal de los ultimos k_dc simbolos propios, simbolo a simbolo (con o sin trama propia).
        hist = []
        for f in range(F + 1):
            for n in range(N_SIM_SLOT):
                a0 = ini_simbolo(propio, f, n)
                hist.append(fft_ventana(y, a0 + CP)[DC] / np.sqrt(FFT))
                fin = ini_simbolo(propio, f + 1, 0) if n == N_SIM_SLOT - 1 else a0 + LSIM
                if propio == "UL" and n == 9 and GEOM != "hd":
                    fin = ini_simbolo(propio, f, 10)
                r[a0:fin] -= np.mean(hist[-k_dc:])
    yd_ref = rx(d_imp, cuantizar=False)
    ci = np.array(CTRL[deseado])
    err_dat, pot_dat, err_ctl, pot_ctl = [], [], [], []
    ok_t, tot_t = 0, 0
    INFO["ctl_por_trama"], INFO["dat_por_trama"], INFO["fallos_f"], INFO["falsas"] = {}, {}, [], 0
    INFO['res_pil'] = {}
    for f in range(M, F):
        if f in omit_des:
            continue
        ep_f = []
        Yc, ec_f, pc_f, ed_f, pd_f = {}, [], [], [], []
        for n in range(1, N_SIM_SLOT):
            ini = ini_simbolo(deseado, f, n) + delta + CP - 4
            tt = np.arange(ini, ini + FFT)
            der = np.exp(-2j * np.pi * eps * tt / FFT)
            Y = np.fft.fftshift(np.fft.fft(r[ini:ini + FFT] * der)) / np.sqrt(FFT)
            D = np.fft.fftshift(np.fft.fft(yd_ref[ini:ini + FFT] * der)) / np.sqrt(FFT)
            di = np.array(datos(offset(n)))
            e = Y - D
            pi_ = np.array(pilotos(offset(n))); ep_f.append(np.abs(e[pi_]) ** 2)
            err_dat.append(np.abs(e[di]) ** 2); pot_dat.append(np.abs(D[di]) ** 2)
            err_ctl.append(np.abs(e[ci]) ** 2); pot_ctl.append(np.abs(D[ci]) ** 2)
            ec_f.append(np.abs(e[ci]) ** 2); pc_f.append(np.abs(D[ci]) ** 2)
            ed_f.append(np.abs(e[di]) ** 2); pd_f.append(np.abs(D[di]) ** 2)
            Yc[n] = Y[ci]
        INFO["res_pil"][f] = float(10 * np.log10(np.mean(np.concatenate(ep_f)) / p_d))
        INFO["ctl_por_trama"][f] = float(10 * np.log10(np.mean(pc_f) / np.mean(ec_f)))
        INFO["dat_por_trama"][f] = float(10 * np.log10(np.mean(np.concatenate(pd_f)) / np.mean(np.concatenate(ed_f))))
        if words is not None:
            Href = np.mean([Yc[n] for n in range(12, N_SIM_SLOT)], axis=0) / np.sqrt(2)
            bits = []
            for n in range(1, 12):
                bits += [int(v > 0) for v in np.real(Yc[n] * np.conj(Href))]
            w = 0
            for bt in bits[:32]:
                w = (w << 1) | bt
            ok = ((w >> 16) & 0xFFFF) == crc16((w & 0xFFFF).to_bytes(2, "big")) and w == words[f + 1]
            falso = ((w >> 16) & 0xFFFF) == crc16((w & 0xFFFF).to_bytes(2, "big")) and w != words[f + 1]
            INFO["falsas"] += int(falso)
            ok_t += int(ok); tot_t += 1
            if not ok:
                INFO["fallos_f"].append(f)
    sinr_dat = 10 * np.log10(np.mean(np.concatenate(pot_dat)) / np.mean(np.concatenate(err_dat)))
    sinr_ctl = 10 * np.log10(np.mean(np.concatenate(pot_ctl)) / np.mean(np.concatenate(err_ctl)))
    return {"sinr_dat": sinr_dat, "sinr_ctl": sinr_ctl, "ctl_ok": ok_t, "ctl_tot": tot_t}


def palabras(lado, F, rng):
    from SDR.inband_control import InbandPacketBuilder as B
    if lado == "gw":     # el Gateway decodifica el Formato C del Cliente
        return [B.build_format_c(int(rng.integers(4)), 0, -60, rng.uniform(0, 40)) for _ in range(F + 2)]
    return [B.build_format_b(int(rng.integers(4)), int(rng.integers(38)), int(rng.integers(3)), 0, 0) for _ in range(F + 2)]

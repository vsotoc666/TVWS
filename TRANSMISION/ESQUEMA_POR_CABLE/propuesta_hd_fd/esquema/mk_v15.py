import re
B = lambda f: open(f).read()
s = B("ESPEC_v14.md")
def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:90])
    s = s.replace(a, b)
# --- cabecera
rep("Especificación v14\n", "Especificación v15\n")
rep("- v14 = v13 más", "- v15 = v14 más las correcciones de la **decimoquinta verificación** (2 bloqueantes y 10 menores, evidencia en `/tmp/claude-1000/s/890697729072/scratchpad/verif15/`) y las decisiones de la ronda 15 (§0.2j): Targeted Rendezvous sin bloqueo mutuo, vuelta del TX con Ĥ_SI y tono re-estimados con tramas con señal, SIC de dos modos elegidos por medición, D1 sin extras dentro de una extensión. La opción S queda confirmada. Criterio: robustez y simplicidad.\n- v14 = v13 más")
rep("§26 (v12→v13) y **§27 (v13→v14)**.", "§26 (v12→v13), §27 (v13→v14) y **§28 (v14→v15)**.")
# --- 0.2j
rep("### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`", B("v15_02j.md") + "\n### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`")
# --- filas R14 marcadas
rep("El Gateway sigue silenciado hasta la última captura de la ventana (VS1 más las extras de confirmación).",
    "El Gateway sigue silenciado hasta la última captura de la ventana (VS1 más las extras de confirmación). **(v15, R15-5: reemplazado, cada captura tiene su propio silencio.)**")
rep("| R14-2 | **Vuelta del TX (T_on) sin re-estimar Ĥ_SI.**", "| R14-2 | **(Reemplazada en la v15 por R15-2.)** **Vuelta del TX (T_on) sin re-estimar Ĥ_SI.**")
rep("y **12 tramas** para la confirmación (la v13 omitía 10-12 sin decirlo) |", "y **12 tramas** para la confirmación (la v13 omitía 10-12 sin decirlo). **(v15, R15-4)** 14 en la variante N = 6 |")
rep("el Cliente va al canal de arranque después de **K = 3** pasadas sin baliza;", "el Cliente va al canal de arranque después de **K = 3** pasadas sin baliza (**(v15)** reemplazado por R15-1);")
# --- §9.2 punto 7 y regla (d)
rep("127 queda para \"sin VS1 programada\". Lo que sigue queda como historia.",
    "127 queda para \"sin VS1 programada\". **(v15, R15-6)** Con una sola cabecera HD que mueve la fase (candidata), el Cliente silencia su TX en la VS1 vigente y en la candidata, como en FD. Lo que sigue queda como historia.")
rep("El Gateway silencia su TX después de su último DL antes de la VS1, y el Cliente después de su último UL, por el calendario de `fase_vs1` (FD, y HD desde R14-3).",
    "**(v15, R15-5)** Cada nodo silencia su TX al empezar el silencio común de esa captura: después de la última trama que transmite y de la última que recibe antes de ella. El Cliente conoce la VS1 por el calendario de `fase_vs1` (FD, y HD desde R14-3). Cada extra de confirmación tiene su propio silencio; en las extras HD el T_off del Gateway empieza después del UL j+5.")
rep("- No queda ningún estado indefinido: cada VS1 con A no libre termina en D1",
    "- **(v15, R15-4)** Si la VS1 con A no libre es la de una extensión de R8-4 (válida, sin marca), D1 sale sin extras: ≤ 277.0 ms.\n- No queda ningún estado indefinido: cada VS1 con A no libre termina en D1")
# --- Targeted Rendezvous
i = s.index("  - **(v14, R14-6) Targeted Rendezvous sin confirmación vigente**")
j = s.index("292 ms más la adquisición.", i) + len("292 ms más la adquisición.")
s = s[:i] + B("v15_tr.md").rstrip("\n") + s[j:]
assert s.count("R14-6) Targeted Rendezvous sin confirmación vigente") == 0
# --- evacuacion
k = s.index("| Variante FD N = 6, contaminación: la VS1 HD caería en j+20")
k2 = s.index("\n", k) + 1
s = s[:k2] + B("v15_evac.md") + s[k2:]
rep("- **Máximo de DL omitidos de R8-4 (R14-5):** 8 tramas para la extensión por contaminación (sin cambio) y **12 tramas para las extras de confirmación**",
    "- **Máximo de DL omitidos de R8-4 (R14-5):** 8 tramas para la extensión por contaminación (sin cambio) y **12 tramas para las extras de confirmación** (**(v15, R15-4)** 14 en la variante N = 6; dentro de una extensión ya no hay extras)")
# --- §9.3: linea de costo de W, paso 2 (modo de SIC), secuencia de arranque
rep("así que el Formato A no pierde ninguna repetición.",
    "así que el Formato A no pierde ninguna repetición. **(v15, R15-2)** Sí la pierde en la vuelta del TX después de una VS1: el Cliente borra las palabras de los DL j+4..j+6 (3, no 2), y con ellas la repetición del Formato A del DL j+6 de una evacuación nominal. No cambia ninguna latencia: quedan 19 repeticiones y el `ConfirmadorControl` pide 2.")
rep("2. **SIC adaptativa por ρ.**\n",
    "2. **SIC adaptativa por ρ.**\n   - **(v15, R15-3) Reemplazado.** Hay dos modos: \"apagada\" y \"CPE por símbolo con rampa\" (la fase de la recta de CPE se interpola dentro del símbolo). Después de cada VS1 se elige el de mayor SINR medido en los pilotos de la ventana de decisión, calculando los dos residuos sobre las mismas muestras. Cambia solo si el otro gana por ≥ 1 dB. ρ se calcula después de desrotar la CPE por símbolo y queda solo como diagnóstico. Se retiran los umbrales 10 / 30 dB y el modo \"CPE por trama\" (criterio 14). La tabla y las notas que siguen quedan como historia.\n")
rep("**(v14)** Salvo el silencio planificado de la VS1 (R14-2), si MT-09 confirma la continuidad de Ĥ_SI.",
    "**(v15, R15-2 y R15-6)** Salvo el silencio planificado de la VS1: Ĥ_SI y el tono se re-estiman con la 1.ª trama propia con señal después de T_on, sin pasar por HD. Si el control de profundidad falla (residuo > 3 dB sobre el esperado), se repite la secuencia de arranque.")
# --- Prueba 17
rep("11. **Adaptación de la SIC**: el modo (apagada / CPE por trama / CPE por símbolo) solo cambia en la trama siguiente a una VS1.",
    "11. **Adaptación de la SIC**: el modo (**(v15, R15-3)** apagada / CPE por símbolo con rampa, elegido por SINR medido; la v14 tenía además CPE por trama) solo cambia en la trama siguiente a una VS1.")
rep("    - **Requerido (secuencia de arranque):** con el TX recién habilitado,",
    "    - **Requerido (secuencia de arranque):** **(v15, R15-6)** exento el silencio planificado de la VS1, que sigue R15-2 (criterio 14). Con el TX recién habilitado,")
rep("      - **fuga residual de 5 a 20 dB sin primario:** 0 VS1 con A no libre en ≥ 3000 VS1 por ONNX (cota 95 % ≤ 1·10⁻³), y por lo tanto 0 D1;",
    "      - **fuga residual de 5 a 20 dB sin primario** (**(v15, R15-7)**): con la **CNN sola**, 0 VS1 con A no libre en ≥ 3000 VS1 por ONNX (cota 95 % ≤ 1·10⁻³); **con la guarda**, 0 VS1 no libres solo con 5-15 dB. A 20 dB la guarda dispara en el 88-96 % por el error del estimador (verificador, `verif15/logs/pa15v_fuga.txt`), lo que es una lectura segura. Se requiere 0 D1 por emergencia;")
rep("El Cliente, después de K = 3 pasadas por Top 4 sin baliza, va al canal de arranque, y no transmite en ningún momento sin haber recibido un DL.",
    "El Cliente, después de K = 3 pasadas por Top 4 sin baliza, va al canal de arranque, y no transmite en ningún momento sin haber recibido un DL. **(v15)** Las fases y los plazos son los de R15-1 (Prueba 18).")
i = s.index("14. **(v14, R14-2) Vuelta del TX después de la VS1 (requerido).**")
j = s.index("\n\n### 13.2 4a-3 (HD)", i)
s = s[:i] + B("v15_c14.md").rstrip("\n") + s[j:]
# --- Prueba 18
i = s.index("- **(v14, R14-6) Targeted Rendezvous:** con el Gateway confirmando")
j = s.index("\n", i)
s = s[:j+1] + B("v15_p18.md") + s[j+1:]
s = s[:i] + s[i:].replace("- **(v14, R14-6) Targeted Rendezvous:**", "- **(v14, R14-6; reemplazado en la v15 por el punto siguiente) Targeted Rendezvous:**", 1)
rep("Se verifica que el `PlanificadorControl` nunca omite más de 12 DL seguidos por confirmación",
    "Se verifica que el `PlanificadorControl` nunca omite más de 12 DL seguidos por confirmación (**(v15)** 14 en N = 6)")
# --- 12.3
rep("**(v14) Cambios agregados por la ronda 14** (texto de reemplazo; no aplicados):",
    B("v15_123top.md").rstrip("\n") + "\n\n**(v14) Cambios agregados por la ronda 14** (texto de reemplazo; no aplicados):")
# --- 14
rep("| MT-11 (v14) | El CFO de la SI decide", "| MT-11 (v14; reemplazada en la v15) | El CFO de la SI decide")
k = s.index("| MT-11 (v14; reemplazada en la v15) |"); k2 = s.index("\n", k) + 1
s = s[:k2] + B("v15_14.md") + s[k2:]
# --- 15
k = s.index("| E61 |"); k2 = s.index("\n", k) + 1
s = s[:k2] + B("v15_15.md") + s[k2:]
# --- 28
s = s.rstrip("\n") + "\n" + B("v15_28.md")
open("ESPEC_v15.md", "w").write(s)
print("ok", s.count("\n"))

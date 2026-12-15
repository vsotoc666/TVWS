import re
B = lambda f: open(f).read()
s = B("ESPEC_v15.md")
def rep(a, b, n=1):
    global s
    c = s.count(a); assert c == n, (c, a[:100]); s = s.replace(a, b)
def linea(ini, b):
    """reemplaza la linea entera que empieza con ini"""
    global s
    assert s.count("\n" + ini) == 1, (s.count("\n" + ini), ini[:90])
    i = s.index("\n" + ini) + 1; j = s.index("\n", i); s = s[:i] + b.rstrip("\n") + s[j:]
def tramo(ini, fin, b):
    global s
    assert s.count(ini) == 1, (s.count(ini), ini[:90]); i = s.index(ini); j = s.index(fin, i); s = s[:i] + b + s[j:]
V = "/tmp/claude-1000/s/890697729072/scratchpad/verif16/"
# cabecera
rep("Especificación v15\n", "Especificación v16 (cierre)\n")
rep("- v15 = v14 más", f"- v16 = v15 (que el coordinador comunicó como confirmada, sin bloqueantes) más los **14 menores de la decimosexta verificación** (evidencia en `{V}`; decisiones en §0.2k). Versión de cierre: ningún mecanismo fuera de esos 14 puntos.\n- v15 = v14 más")
rep("§27 (v13→v14) y **§28 (v14→v15)**.", "§27 (v13→v14), §28 (v14→v15) y **§29 (v15→v16)**.")
rep("y los de la v14 en `ESQ/ia15/logs/`.", "los de la v14 en `ESQ/ia15/logs/`, los de la v15 en `ESQ/ia16/logs/` y los de la v16 en `ESQ/ia17/logs/`.")
# 0.2j marcada, 0.2k nueva
rep("| R15-1 | **Targeted Rendezvous en 3 fases", "| R15-1 | **(Reemplazada en la v16 por R16-5 a R16-11; las cifras de esta fila son históricas.)** **Targeted Rendezvous en 3 fases")
rep("| R15-2 | **Vuelta del TX (T_on)", "| R15-2 | **(Corregida en la v16: ventana de Ĥ_SI, R16-2; control de profundidad, R16-1. Las pérdidas \"≤ 0.3 / 0.8 dB\" valían solo a SIR_in −27 dB.)** **Vuelta del TX (T_on)")
rep("| R15-3 | **SIC con dos modos, elegidos por medición**", "| R15-3 | **(Histéresis corregida en la v16, R16-14.)** **SIC con dos modos, elegidos por medición**")
rep("En las extras HD, el Gateway transmite los DL j+4 y j+5 y su T_off empieza después del UL j+5.", "En las extras HD, el Gateway transmite el DL j+4 y recibe el UL j+5, y su T_off empieza después de ese UL (**(v16, R16-13)** redacción corregida).")
rep("termina antes de la primera trama que ese nodo recibe después del silencio", "termina antes de la primera trama que ese nodo **transmite o recibe** después del silencio")
rep("### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`", B("v16_02k.md") + "### 0.3 Cambios a `TRANSMISION/ESQUEMA_POR_CABLE/README.md`")
# evacuacion: tabla vieja -> puntero; tabla unica
tramo("  (v8; **recalculada en la v9 con el offset", "  El objetivo es < 300 ms, así que N = 1",
      "  **(v16)** Las cifras están en la tabla única de evacuación, más abajo: con N = 1 el peor caso es **298.5 ms** (fila 6); con N = 2, esperando la VS1 FD siguiente, serían ≈ 404 ms.\n\n")
tramo("| Caso (v14: VS1 con los dos TX silenciados;", "- **Filas que la v14 elimina**", B("v16_evac.md") + "\n")
tramo("- **Todas las filas que se usan quedan bajo 300 ms;", "- **Máximo de DL omitidos de R8-4", "")
rep("y ese caso lo cubre el timeout de enlace caído (24 tramas = 51.7 ms)", "y ese caso lo cubre el timeout de enlace caído (24 tramas = 51.7 ms, sin contar VS1 ni VS2)")
# (d)
rep("Los dos T_on terminan antes de la primera trama que cada nodo recibe después del silencio.", "Los dos T_on terminan antes de la primera trama que cada nodo **transmite o recibe** después del silencio (**(v16, R16-13)**; el Gateway transmite antes de recibir).")
rep("en las extras HD el T_off del Gateway empieza después del UL j+5.", "en las extras HD el Gateway transmite el DL j+4, recibe el UL j+5 y recién después empieza su T_off.")
rep("(válida, sin marca), D1 sale sin extras: ≤ 277.0 ms.", "(válida, sin marca), D1 sale sin extras: ≤ 277.0 ms con N = 4 y ≤ 281.3 ms con la variante N = 6.")
tramo("  - **(v15, R15-1; reemplaza el punto de R14-6) Targeted Rendezvous sin bloqueo mutuo** (coherente", "- En el camino degradado (VS1 HD después", B("v16_tr.md"))
# 9.3 / 9.4 / 9.6 / 11
P = B("v16_sic.txt").split("\n%%\n")
tramo("   - **(v15, R15-3) Reemplazado.** Hay dos modos", "   - ρ es la SNR de estimación", P[0].strip("\n") + "\n")
rep("Al volver se conserva Ĥ_SI, se reinicia la CPE y se re-estima el tono a con las tramas desde T_on (criterio 14).", P[1].strip())
rep("Ĥ_SI y el tono se re-estiman con la 1.ª trama propia con señal después de T_on, sin pasar por HD. Si el control de profundidad falla (residuo > 3 dB sobre el esperado), se repite la secuencia de arranque.", P[2].strip())
linea("- **Salvaguarda:** en cada VS1", P[3])
rep("FD solo con SIC verificada (ρ ≥ 30 dB) en cada VS1.", "FD solo con la SIC verificada en cada VS1: **(v16, R16-12)** modo \"CPE por símbolo con rampa\" elegido por SINR medido (R15-3, R16-14) y control de profundidad sin disparo (R16-1). Ya no se usa ρ.")
rep("- D0, Targeted Rendezvous y Formato C no cambian (", "- **(v16, R16-12)** El Targeted Rendezvous cambia: tres fases, recorrido común y lista fija de respaldo (§9.2 (d)). La D0 y el Formato C no cambian (")
# criterios
rep("E se calibra **en SIR_in = 0** de la misma corrida (CPE por símbolo); para la región de CPE por trama se calibra E en SIR_in = +20.", "E se calibra **en SIR_in = 0** de la misma corrida (CPE por símbolo). **(v16, R16-12)** El modo \"CPE por trama\" ya no existe, así que no hay una segunda calibración.")
linea("3. **Nunca peor que sin SIC**", P[4])
tramo("11. **Adaptación de la SIC**", "12. **Bordes de la VS1, huecos largos", P[5].strip("\n") + "\n")
tramo("14. **(v14, R14-2; rehecho en la v15", "### 13.2 4a-3 (HD)", P[6].strip("\n") + "\n\n")
# Prueba 18
tramo("- **(v14, R14-6; reemplazado en la v15 por el punto siguiente) Targeted Rendezvous:**", "- **(v15, R15-4) Extensión con A no libre:**", B("v16_p18.md"))
rep("    - en las extras HD" if s.count("    - en las extras HD, el T_off del Gateway empieza después del UL j+5") else "  - en las extras HD, el T_off del Gateway empieza después del UL j+5", "  - en las extras HD, el Gateway transmite el DL j+4 y recibe el UL j+5; su T_off empieza después de ese UL")
rep("Las fases y los plazos son los de R15-1 (Prueba 18).", "Las fases y los plazos son los de §9.2 (d) (**(v16)** R16-5 a R16-11, Prueba 18).")
k = s.index("| R8-4 | **VS1 contaminada:**"); k2 = s.index("\n", k); fila = s[k:k2]
assert fila.count("**N = 1** (evacuación") == 1
s = s[:k] + fila.replace("**N = 1** (evacuación", "**N = 1** (**(v16)** cifra vigente: 298.5 ms, tabla única de §9.2; historia: evacuación") + s[k2:]
# 12.3, 14, 15
rep("**(v15) Cambios agregados por la ronda 15** (texto de reemplazo; no aplicados):", B("v16_123.md") + "**(v15) Cambios agregados por la ronda 15** (texto de reemplazo; no aplicados):")
rep("| `README.md` | §7.4 Targeted Rendezvous | **(v15, R15-1; reemplaza la fila de la v14)**", "| `README.md` | §7.4 Targeted Rendezvous | **(v15, R15-1; reemplazada en la v16, ver la fila de arriba)**")
linea("| T_retune (v15) |", B("v16_14.md"))
k = s.index("\n| E67 |") + 1; k2 = s.index("\n", k) + 1; s = s[:k2] + B("v16_15.md") + s[k2:]
s = s.rstrip("\n") + "\n" + B("v16_29.md")
assert "@@" not in s, re.findall(r"@@\w+@@", s)
open("ESPEC_v16.md", "w").write(s); print("ok", s.count("\n"))

import re
T=open("ESPEC_v16_pre30.md").read()
def rep(a,b,n=1):
    global T
    c=T.count(a); assert c==n,(c,a[:110]); T=T.replace(a,b)
def linea(p,b,n=1):
    global T
    L=T.split("\n"); I=[i for i,l in enumerate(L) if l.startswith(p)]; assert len(I)==n,(len(I),p[:110])
    for i in I: L[i]=b(L[i]) if callable(b) else b
    T="\n".join(L)
def tramo(a,z,b):
    global T
    assert T.count(a)==1,(T.count(a),a[:110]); i=T.index(a); j=T.index(z,i); T=T[:i]+b+T[j:]
def marca(p,t): linea(p,lambda l:l.replace("| ","| "+t+" ",2).replace("| "+t+" ","| ",1) if 0 else "|".join(l.split("|")[:2]+[" "+t+l.split("|")[2]]+l.split("|")[3:]))
# --- encabezado
rep("Versión de cierre: ningún mecanismo fuera de esos 14 puntos.","Versión de cierre: ningún mecanismo fuera de esos 14 puntos. **Corregida tras la verificación de la v16 (10 menores, sin bloqueantes): ver §30.** Donde un texto marcado con fecha anterior contradiga a §30 o a la tabla única de evacuación de §9.2, valen estos últimos.")
# --- §0.2: filas con cifras reemplazadas
marca("| R8-4 |","**(§30-5: si la extensión falla, D1 directo, 277.0 ms; se retira la vuelta a HD)**")
marca("| R9-8 |","**(reemplazada por §30-5)**")
marca("| R10-5 |","**(§30-5: la espera vale, pero ahora se cumple en HD en el canal nuevo, después del salto; reglas en §9.2, punto 8)**")
marca("| R10-7 |","**(§30-5: se retira la VS1 HD en j+18)**")
marca("| R11-6 |","**(§30-5: ningún camino llega ya a 298.5 ms)**")
marca("| R12-2 |","**(§30-5: D1 sale directo de la extensión fallida, sin VS1 HD: 277.0 ms)**")
marca("| R14-6 |","**(§30-5: peor caso 294.2 ms)**")
L=T.split("\n")
for k,pat in (("R11-5","| R11-5 |"),):
    if any(l.startswith(pat) for l in L): marca(pat,"**(§30-5: vigente; la espera se cumple en HD en el canal nuevo y n sobrevive al salto)**")
rep("189 ms / 441 ms / 2.96 s; respaldo ≤ 11.9 s y peor caso 61.2 s |","**(cifras de §30)** máximos sin pérdidas de 222 ms / 540 ms / 3.00 s; lista fija 12.7 s y peor caso 56.1 s |")
linea("| R16-8 |","| R16-8 | **Respaldo de vivacidad**: tras N = 2 vueltas del Cliente sin encuentro, **(§30-4)** lista fija de configuración, idéntica en los dos nodos y limitada a canales autorizados (por defecto 14-36 y 38-50), con las mismas reglas de confirmación | §9.2 (d), Prueba 18 |")
linea("| R16-9 |","| R16-9 | **Encuentro parcial**: si deja de llegar el DL, el Cliente silencia su TX y sigue el recorrido donde estaba. **(§30-3)** El Cliente da el enlace por hecho a los 6 ciclos seguidos; el Gateway, con 12 ciclos sin UL, recorre de nuevo | §9.2 (d), Prueba 18 |")
linea("| R16-10 |","| R16-10 | **Exclusión respecto de A** hasta t_DL + 12 ciclos + los ciclos excluidos del timeout + T_off; en HD, **(14 + d) ciclos + T_off (§30-1)**. La misma exclusión respecto del último X en que emitió (§30-6) | §9.2 (d), Prueba 18 |")
# --- VS1 contaminada
rep("y solo ese detector dispara la extensión y la vuelta a HD.","y solo ese detector dispara la extensión y, si falla, D1.")
rep("""- Si la VS1 sigue contaminada al final de la extensión (un Cliente que no cumple la regla), el Gateway **vuelve a HD** y hace la VS1 en HD (**(v10)** en la trama j+18, R10-7), donde es implícita (omite un DL y el Cliente calla por "UL k solo tras DL k"). **N = 1 VS1 contaminada.**""",
"""- **(§30-5) Si la extensión falla** (al terminar las 8 tramas adicionales no hubo 4 seguidas sin UL), el Gateway **dispara D1 directo**, sin extras, con N = 4 igual que con N = 6. El Formato A sale en el DL j+14 (**277.0 ms**); con N = 6, en el DL j+16 (281.3 ms). Si no hay destino confirmado, vale R13-3: deja de emitir en A y pasa a Targeted Rendezvous. No se cae a HD para repetir la VS1. **N = 1 VS1 contaminada.**
  - **Costo:** un salto que puede ser innecesario, porque el canal quedó sin juzgar, no declarado ocupado.
  - **Frecuencia esperada** [C]: ~0 con un Cliente que cumple R8-1 y R8-3 (calla a más tardar 4 tramas después de la última cabecera). Por falsas alarmas del detector (≤ 10⁻⁴ por VS1, 6.6 VS1/s): la cota holgada, suponiendo que toda falsa alarma arruina también la extensión, es un salto cada ~25 min. Para fallar, la extensión necesita al menos una falsa alarma más: si son independientes, ≤ ~10⁻⁸ por VS1, uno cada ~6 meses [S: independencia].
  - **Después del salto por extensión fallida, el enlace arranca en HD en el canal nuevo y espera antes de habilitar FD** (R11-5, punto 8 de abajo). Cada extensión fallida registra un evento `extension_fallida`.""")
tramo("  **(v16)** Las cifras están en la tabla única","\n  El objetivo es < 300 ms","  **(§30-5)** Las cifras están en la tabla única de evacuación, más abajo: con N = 1 la contaminación cuesta **277.0 ms** (fila 6); con N = 2, esperando la VS1 FD siguiente, serían ≈ 404 ms.\n")
rep("así que N = 1 con extensión es lo máximo que cabe.","así que N = 1 es lo máximo que cabe.")
tramo("8. **(v10, R10-5; corregido en la v11 como R11-5) Vuelta a FD","   - **(v11) n baja de 1 en 1:**","""8. **(R11-5, restaurado en §30-5) Vuelta a FD después de un salto por extensión fallida.**
   - La extensión fallida dispara D1 directo. En el canal nuevo el enlace arranca en **HD** y no habilita FD durante **H = 70·2^n ciclos** desde el primer DL en ese canal, con n ∈ 0..4. Cada salto por esta causa sube n en 1 (tope 4) después de calcular su H: 0.3, 0.6, 1.2 y 2.4 s.
   - **Tope: FD deshabilitado.** El salto que entra con n = 4 (le tocaría H = 4.8 s; es el 5.º si nada bajó n) deja **FD deshabilitado**: el enlace sigue en HD, también después de otros saltos, y el Gateway avisa al operador (evento `fd_deshabilitado`). FD solo se rearma a mano, y eso pone n = 0. El enlace no cesa.
   - **n es del par de nodos, no del canal:** lo lleva el Gateway y sobrevive al salto y al Targeted Rendezvous. Solo vuelve a 0 al bajar de a 1 (punto siguiente) o al reiniciar la sesión a mano. Un salto por un primario no cambia n.
""")
rep("Qué corta la racha:** cualquier VS1 FD marcada por el detector, la resuelva o no la extensión.","Qué corta la racha:** cualquier VS1 FD marcada por el detector, la resuelva o no la extensión. Un salto por un primario no la corta.")
rep("Las caídas a HD por otras causas (gate de FD, §9.6; re-estimación)","Los pasos a HD por otras causas (gate de FD, §9.6; re-estimación)")
rep("no es una caída por contaminación, no cambia n,","no cambia n,")
rep("   - Pasado H, vuelve a FD con la secuencia normal:","   - Pasado H, y si cumple el gate de §9.6, vuelve a FD con la secuencia normal:")
tramo("   - [V `ESQ/modo12.py` (copia","**Evacuación con el cambio de modo (R9-8;","""   - **En HD el mismo Cliente no contamina** si respeta "UL k solo tras DL k": la VS1 HD omite los 2 DL, así que no hay UL que transmitir aunque ignore el calendario. [V `ESQ/ia18/back18.py` (A)] 0 de 4000 VS1 con UL dentro del silencio, con 0, 10 y 50 % de DL perdidos. En FD, 4000 de 4000.
   - **Final para el que también contamina en HD.** Hay dos formas: transmite sin haber recibido DL (extensión fallida en HD), o deja el TX habilitado y su fuga da L_DC > 20 dB (A no libre solo por la guarda, con la CNN en libre). El Gateway cuenta m = eventos de estas dos clases **en HD**; 30 VS1 HD limpias seguidas ponen m = 0. **Con m = 3 no salta: deja de emitir, no entra en Targeted Rendezvous y avisa al operador** (evento `enlace_detenido_contaminacion`). Solo se rearma a mano. El Gateway calla, pero no puede callar a un Cliente que transmite sin recibir DL: por eso el aviso pide apagarlo.
   - [V `ESQ/ia18/tope18.py`, `ESQ/ia18/logs/tope18.txt`, 400 corridas por celda; la última columna, `ESQ/ia18/back18.py`] Saltos en mediana (mín-máx si difieren):

     | Cliente | Saltos en 60 s / 10 min | Queda en HD a los | Tiempo en FD, 60 s / 10 min | Sin espera ni tope: saltos en 60 s / 10 min |
     |---|---|---|---|---|
     | Cumple | 0 / 0 | nunca | 99.8 / 100 % | 0 / 0 |
     | Nunca calla en FD, limpio en HD | **5 / 5** | **5.7 s** | 1.6 / 0.2 % | 203 / 2034 |
     | Falla 1 de cada 11 VS1 FD | **5 / 5** | **13.2 s** | 14.2 / 1.4 % | 33 / 332 |
     | Falla 1 de cada 30 VS1 FD | 5 / 5 | 27.5 s | 38 / 3.8 % | — |
     | **Falla 1 de cada 31 VS1 FD** | 11 (11-12) / **119** | **nunca** | 94 / 94 % | — |
     | Falla 1 de cada 40 VS1 FD | 9 / 93 (93-94) | nunca | 95 / 95 % | — |
     | Nunca calla, también en HD | 2 (2-3) / ídem | cese a los 0.5 s | ~0 % | 265 / 2648 |
     | 1 de cada 11, también en HD | 5 / 5 | 8.6 s, y cese a los 10.2 s | 8.5 / 0.9 % | 34 / 347 |

   - **El Cliente que cumple no llega al tope en 24 h:** 0 de 2000 corridas de 24 h, con Pfa de 10⁻⁴ por VS1 (la cota del detector) y suponiendo que toda falsa alarma arruina la extensión. n máximo: 2. Con ese supuesto pesimista hay 58 saltos por día (31-85). Con Pfa 10 veces mayor, 3 de 2000 llegan al tope.
   - **Lo que queda:** un Cliente que falla menos de 1 de cada 30 VS1 no llega al tope, porque cada racha de 30 limpias baja n: salta hasta ~12 veces por minuto sin fin. Se ve por la cuenta de eventos `extension_fallida`. La simulación supone que siempre hay un destino confirmado; si no lo hay, vale R13-3, y n, la espera y el estado de FD deshabilitado se conservan.

""")

# --- L_p y tabla
tramo("**Requisito (v14, corrige la v13): L_p ≤ 4.40 ms**","L_p acota el tamaño","""**Requisito: L_p ≤ 4.40 ms** en el p99. Con la captura terminando lo más tarde posible (0.1 ms antes del primer DL después del silencio), la holgura exacta es **4.4066 ms** [C `ESQ/ia18/evac18.py`, `ESQ/ia18/logs/evac18.txt`]. **(§30-5)** Pasarla por hasta un ciclo ya no rompe los 300 ms en ninguna fila: con 4.41 ms el peor caso sube a 298.5 ms. Los límites para quedar < 300 ms son **8.71 ms con N = 4 y HD** (lo fija la fila 7) y **6.69 ms con N = 6** (lo fija la 2.ª extra). El requisito se mantiene en 4.40 ms porque es el que da las cifras de la tabla. """)
rep("**(v16) Tabla única de evacuación.**","**(v16, corregida en §30-5) Tabla única de evacuación.**")
linea("| 6 | **FD N = 4 contaminada","| 6 | **FD N = 4 contaminada, extensión sin éxito: D1 directo** | DL j+14 | **277.0 ms** |")
linea("| 7 | Captura de X",lambda l:l.replace("**≤ 294.2 ms**","**≤ 294.2 ms (PEOR CASO)**"))
linea("| 9 | Variante N = 6",lambda l:l.replace("≤ 294.2 ms**","≤ 294.2 ms (PEOR CASO)**"))
rep("D1 directo (con una VS1 HD serían 302.9 ms)","D1 directo")
tramo("- **El peor caso de todo el diseño es la fila 6","- Esperar la VS1 FD siguiente","""- **El peor caso de todo el diseño es 294.2 ms (filas 7 y 9).** Queda 5.8 ms bajo el objetivo de 300 ms. Con N = 4 y sin una captura de R11-4 en curso, el máximo es 285.6 ms (fila 3).
- **Todas las filas suponen L_p ≤ 4.40 ms.** Con 4.41 ms las que usan toda la holgura pasan al DL par siguiente (+4.3 ms): el máximo queda en 298.5 ms, todavía dentro del objetivo.
""")
linea("- Origen de las cifras: `ESQ/ia15/t15.py`","- Origen de las cifras: `ESQ/ia18/evac18.py` [C], que reproduce las del verificador (`verif17/misc/evac17v.py`, `verif17/logs/evac.txt`).")
linea("- **(v12, R12-2) Una VS1 HD marcada después de una extensión sin éxito","- **(§30-5) Retiradas** la regla de R12-2 (VS1 HD marcada tras la extensión) y la VS1 HD repetida después de una extensión sin éxito: D1 sale directo de la extensión fallida.")
tramo("- **(v10) La VS1 HD tras una extensión sin éxito","- **(v12) Captura de R11-4 y VS1 de A.**","")
rep("ni en los ciclos j..j+24 de una evacuación","ni en las tramas j..j+22 de una evacuación")
i=T.index("(2) el camino de contaminación de R8-4 ya no entra"); j=T.index("\n",i); T=T[:i]+"(2) la evacuación llega a 294.2 ms en la 2.ª extra de la confirmación y a 281.3 ms con la extensión fallida (tabla única, filas 8 a 11)."+T[j:]
rep("(extensión; si sigue marcada, HD y VS1 HD en j+18; si esa también, D1 por R12-2)","(extensión; si falla, **(§30-5)** D1 directo)")
linea("- En el camino degradado (VS1 HD después","- En una extensión de R8-4 no hay confirmación: si una captura limpia da p_A ≥ 0.20 (R15-4), o si la extensión falla (§30-5), dispara D1 sin extras.")
# --- Targeted Rendezvous
rep("| t_c | tiempo del Gateway por canal visitado: T_off + T_on + T_retune + 4.17 + L_p + 20 ms de balizas | 36.5 ms |","| t_c | tiempo del Gateway por canal visitado: máx(T_off + T_on + T_retune, 8.0 ms) + 4.17 + L_p + 20 ms de balizas. **(§30-6)** El 8.0 es la espera por la exclusión respecto del X anterior, con T_off del Cliente de 4.313 ms | 36.6 ms |")
rep("| 5 a 38 canales |","| 5 a 36 canales, todos de la lista autorizada (§30-4) |")
rep("| 328 ms con 9 canales |","| 329 ms con 9 canales |"); rep("717 ms con 17; 1155 ms con 29 |","719 ms con 17; 1158 ms con 29 |")
tramo("los dos pasan a una **lista fija: canales 14 a 51","      - No hace falta que cambien a la vez","""los dos pasan a una **lista fija**.
      - **(§30-4) La lista fija es un parámetro de configuración**, idéntico en los dos nodos, en orden ascendente y limitado a canales autorizados. Por defecto: **14-36 y 38-50 (36 canales)**. El 37 (sin atribuir) y el 51 (reservado) quedan fuera hasta la respuesta del MTC (§14). El Top 4 y L_G solo contienen canales de esa lista. El largo, n_F, entra en D_F: si la lista cambia, cambia en los dos nodos.
      - El Cliente cambia al terminar su 2.ª vuelta de la fase 3. El Gateway cambia a los 292 ms + 2·5·D_C de t_DL, con D_C calculado sobre su propia L_G (≈ 6.3 s).
      - El Gateway confirma cada canal igual que en la fase 3. El Cliente escucha D_F = (n_F + 2)·t_c + 20 ms + T_retune ≈ **1.41 s** por canal con n_F = 36. La vuelta del Gateway dura ≤ 1.32 s.
""")
rep("      - **Por qué N = 2:** con N = 1,","      - **Por qué N = 2** (cifras de la v16, con la lista de 38 canales)**:** con N = 1,")
linea("    - **Encuentro parcial (R16-9).**",lambda l:l+"""
      - **(§30-3) Cuándo el Cliente da el enlace por hecho:** al completar **6 ciclos seguidos** con el DL decodificado y el UL enviado (los ciclos de VS1 no cuentan ni cortan la racha). Una ráfaga de 20 ms trae 5 DL como máximo, así que un 6.º DL en la fase 3 prueba que el Gateway recibió un UL y se quedó. Hasta ahí vale la regla de arriba: un solo DL perdido silencia el TX. Desde ahí vale el timeout normal de 12 ciclos; si vence, empieza un Targeted Rendezvous nuevo desde la fase 1.
      - **(§30-3) Qué hace el Gateway:** con el **1.er UL** recibido deja de recorrer y sigue emitiendo en ese canal (enlace provisional). Con **2 UL en ciclos seguidos** (sin contar los de VS1) el encuentro está hecho. Con **12 ciclos sin UL** (sin contar los de VS1) deja de emitir y empieza un recorrido nuevo desde la fase 1, con L_G = canal de arranque + Top 4 vigente y t_DL = ese instante. Es el comportamiento que supuso el verificador, sin cambios.
      - Con 2 ciclos en vez de 6 en el Cliente, las pérdidas del 30 % le hacen dar por hecho un enlace que el Gateway todavía no tiene en ~1800 de ~47 000 casos; con 6, en 1 [V `ESQ/ia18/logs/tr18_12.txt` y `tr18_14.txt`].""")
tramo("    - **Exclusión respecto de A (R16-10).** Mientras","    - Si ningún canal está libre, nadie transmite","""    - **Exclusión respecto de A (R16-10, §30-1).** Mientras el Cliente puede seguir en A con el TX habilitado, toda confirmación aplica R12-1 y la exclusión por tramo respecto de A. Un X excluido se captura cuando vence. El límite es siempre **t_DL + (12 + ciclos excluidos del timeout) ciclos + T_off del Cliente**, que el Gateway calcula con sus propias VS1, VS2 y D0. En HD, con la VS1 de 2 ciclos en la ventana, es **(14 + d) ciclos + T_off**, con d = ciclos de las D0 que cayeron en la ventana. No hay valores fijos.

      | Qué cayó en la ventana del timeout | El Cliente silencia su TX en |
      |---|---|
      | Nada (FD, T_off 1.05 ms) | 52.7 ms |
      | 1 VS1 FD con N = 4 | 61.3 ms |
      | 1 VS1 FD con N = 6, o N = 4 más una VS2 | 70.0 ms |
      | HD, 1 VS1 y D0 de d = 0 / 1 / 2 (T_off 4.313 ms) | 64.6 / 68.9 / 73.2 ms |
      | HD, 1 VS1 y D0 de **d = 3 / 4 / 8 / 16** | **77.5 / 81.8 / 99.1 / 133.5 ms** |

      Los 75 y 99.1 ms fijos de la primera redacción quedaban cortos con d = 3, 4 y 16.
    - **Exclusión respecto del último X (§30-6).** Un Cliente que oyó una ráfaga en X puede tener ahí el TX habilitado cuando el Gateway ya captura el canal siguiente. El Gateway aplica al canal siguiente las mismas reglas (R12-1 y exclusión por tramo), con X en el lugar de A, hasta:
      - ráfaga de 20 ms sin ningún UL: **último DL en X + 1 ciclo + duración del DL + 0.1 ms + T_off**. Por eso t_c es 36.6 ms y no 36.5;
      - estancia de 300 o 600 ms, o un enlace provisional que venció: **último DL en X + 14 ciclos + T_off**, porque el Cliente pudo haber dado el enlace por hecho.
      - Sin esto, la captura del canal siguiente empezaba ~0.02 ms antes de que el Cliente silenciara (verificador, 24.65 contra 24.67 ms con T_off de 1.05 ms).
""")
tramo("    - **Tiempos de reconexión (TTR) desde t_DL**","      - **No simulado:** la lectura de la CNN","""    - **Tiempos de reconexión (TTR) desde t_DL** [V `ESQ/ia18/tr18.py`, `ESQ/ia18/logs/tr18_1..15.txt`, 4000 casos por escenario, semillas nuevas; incluye §30-1, 3, 4 y 6]. Condición de referencia: **T_retune = 3.6 ms, T_off + T_on = 4.313 ms**, d de 0 a 8 ciclos, Pfa 0 y sin pérdidas. **Esta es la tabla única de TTR; §0.2k, §12.3 y la Prueba 18 la citan.**

      | Caso | TTR máximo (referencia) | T_retune = 10 ms | Pfa 5 %, 30 % de DL y UL perdidos: p99 / **máximo observado** | Exigido en la Prueba 18 (sin pérdidas, referencia) |
      |---|---|---|---|---|
      | T1. Destino en el Top 4 del Cliente y oído, con o sin canal de arranque libre | **222 ms** (257 ms con d = 16) | 258 ms | 1.7 / 3.5 s (arranque ocupado: 3.1 / 8.9 s; un solo canal libre del Top 4: 3.2 / 6.1 s) | ≤ 230 ms; ≤ 265 ms con d = 16 |
      | T2. (a) El Cliente no oye X, o (b) Top 4 desactualizado; arranque libre | **540 ms** (575 ms con d = 16) | 559 ms | 3.6 / 12.2 s | ≤ 560 ms; ≤ 595 ms con d = 16 |
      | T3. (a) o (b), más (c) arranque ocupado, con un canal común audible | **3.00 s** | 3.04 s | 10.2 / 18.6 s | ≤ 3.1 s |
      | T4. T3 con L_G de 13 / 17 / 29 canales | **3.12 / 3.63 / 5.63 s** | — | — | ≤ 292 ms + 5·D_C |
      | T5. Sin ningún canal común libre y audible en L_C ∩ L_G (lista fija) | **12.7 s** (mediana 8.9 s) | 15.1 s | 19.3 / 26.8 s | ≤ timeout + 240 ms + 10·D_C + p·D_F (timeout ≤ 94.7 ms con d ≤ 8) |
      | T6. **Peor caso: un solo canal libre, el 50, el último de la lista fija** | **56.1 s** (61.8 s con L_G de 29) | 64.6 s | 158 / 260 s (verificador: 288 s con su modelo y la lista hasta el 51) | ≤ 58 s |
      | Ningún canal libre | sin reconexión y sin emisión | ídem | ídem | nadie emite |

      - p es la posición (1 a 36) del primer canal común libre y audible en la lista fija. La fórmula anterior de T5 ("una vuelta de la lista fija") era corta: el que tarda es el Cliente, que avanza un canal cada D_F.
      - **(§30-10) Con pérdidas o Pfa > 0 no hay cota de TTR.** Esas columnas son p99 y **máximos observados** en la simulación, no garantías: con más casos pueden salir mayores.
      - T1 y T2 suben respecto de la primera redacción (189 y 441 ms) porque el modelo ahora aplica la exclusión real por geometría a cada canal (respecto de A y del último X), usa d de hasta 8 ciclos y exige 2 UL seguidos.
      - **0 casos sin encuentro** en las 15 condiciones corridas, siempre que existiera un canal libre y audible en la lista.
      - Con las reglas de la v15 (D_C fijo en 600 ms, sin respaldo) y L_G de 29 canales, la simulación de la v16 daba TTR de hasta 114 s y **nunca** se encontraban los casos T5 y T6.
      - **T_retune de 28 ms** (límite de la condición de una pasada): la fase 1 deja de servir (T1 sube a 613 ms con arranque libre y a 3.6 s con arranque ocupado) y T6 llega a 91 s.
      - **Pfa de la captura de confirmación de 18 %** (la de los umbrales actuales en VS1), sin pérdidas: T1 tiene p99 de 0.36 s y máximo observado de 0.74 s (arranque ocupado: 2.9 y 5.9 s); T3, máximo observado de 6.3 s; T6, 158 s. De ahí el pedido a IA de Pfa ≤ 5 % (§12.3).
""")
# --- R11-4
linea("- **(v12) Relación con la VS1 HD de A y con el backoff.**","- **(v12, corregido en §30-5 y 8) Relación con la VS1 HD de A.** Mientras dura la captura no hay VS1 HD de A: si un primario aparece en A al empezar, la evacuación queda en **≤ 294.2 ms** con L_p ≤ 4.40 ms (tabla única, fila 7). Por eso no se programa durante una extensión ni durante una evacuación.")
# --- §9.3 paso 5
rep("""en el modo de SIC "CPE por símbolo", y el primer ρ con el deseado presente se mide en la primera VS1.""","""en el modo de SIC "CPE por símbolo"; **(§30-8)** la primera elección de modo por SINR medido (R16-14) se hace en la primera VS1.""")
rep("Si lo supera en **más de 3 dB**, se repite la secuencia de arranque (HD, M = 20).","""Si lo supera en **más de 3 dB**, se repite la secuencia de arranque (HD, M = 20). **(§30-2) Antes de volver a FD se reevalúa el gate de §9.6** con el SIR_in medido en esa fase HD (P_SI en los slots propios, P_deseada en los slots RX, misma ganancia de RX). Si cumple, vuelve a FD con el MCS que admite el gate y la referencia del control se toma de nuevo; si no cumple, **se queda en HD** hasta la próxima secuencia de arranque (salto o reconexión).""")
# --- §12.3
tramo("| `README.md` | §7.4 Targeted Rendezvous | **(v16, R16-5 a R16-11;","\n","""| `README.md` | §7.4 Targeted Rendezvous | **(v16, R16-5 a R16-11, con las correcciones de §30; reemplaza la fila de la v15)**<br>• **Tres fases y un respaldo:** (1) Top 4, 300 ms de plazo para el Gateway en X; (2) canal de arranque, 600 ms; (3) recorrido común: el Cliente escucha D_C ≥ 600 ms por canal y el Gateway recorre todos los Top 4 de los últimos 10 s, confirmando cada canal antes de 20 ms de balizas; (4) tras 2 vueltas sin encuentro, lista fija de configuración, igual en los dos nodos y solo con canales autorizados (por defecto 14-36 y 38-50).<br>• **Encuentro:** el Gateway se queda con el 1.er UL y lo confirma con 2 seguidos; con 12 ciclos sin UL recorre de nuevo. El Cliente da el enlace por hecho a los 6 ciclos seguidos.<br>• **TTR máximo sin pérdidas** (T_retune 3.6 ms, T_off + T_on 4.313 ms): 222 ms con el destino oído; 540 ms si el Cliente no oye X o tiene un Top 4 viejo; 3.00 s si además el canal de arranque está ocupado; 12.7 s por lista fija; 56.1 s en el peor caso (solo el canal 50 libre). Con pérdidas no hay cota.<br>• La VS1 HD dura 8.7 ms (2 ciclos), también en las balizas |""")
rep("(a) en A, entre t_DL y el vencimiento del timeout (hasta 99.1 ms); (b) en X, en un encuentro parcial, entre el T_on del Cliente y su siguiente silencio.","(a) en A, entre t_DL y el vencimiento del timeout ((14 + d) ciclos + T_off; 133.5 ms con d = 16); (b) en X, en un encuentro parcial, entre el T_on del Cliente y su siguiente silencio, visto desde la captura del canal siguiente (§30-6).")
rep("histéresis de la elección de modo (R16-14) |","histéresis de la elección de modo (R16-14); **(§30)** D1 directo con la extensión fallida, espera de R11-5 en HD en el canal nuevo con n del par de nodos, FD deshabilitado hasta rearme manual al llegar al tope, cese con 3 eventos en HD, sin VS1 HD repetida; gate de §9.6 antes de volver a FD; exclusión (14 + d) ciclos + T_off y respecto del último X; lista fija en la configuración |")
rep("captura con el TX deshabilitado en HD, backoff de R11-5 |","captura con el TX deshabilitado en HD, backoff de R11-5 (la espera se cumple en el canal nuevo, §30-5) |")
rep("vuelta a FD y VS1 HD en j+18 en la Prueba 18 |","y vuelta a FD en la Prueba 18 (la VS1 HD en j+18 se retira, §30-5) |")
# --- criterios
rep("promediado en la ventana de decisión (2 dB de histéresis más 0.5 dB de error).","""**(§30-9) promediado en ≥ 8 VS1 seguidas** por punto, sin contar la primera elección después del arranque (2 dB de histéresis más 0.5 dB de error). Una ventana suelta no sirve como criterio: el verificador vio 2.84 dB a +29 dB. Referencia [V `ESQ/ia18/crit3.py`, `logs/crit3.txt`, 3000 VS1 por punto, incluso arrancando en el modo equivocado]: con 8 VS1 la pérdida máxima es 1.87 dB entre +22 y +29 dB; con 4, 2.15 dB; con 1, 4.0 dB.""")
rep("    - **Requerido (Ĥ_SI nueva en T_on):** con retardos","""    - **Requerido (§30-2), gate antes de volver a FD**, con un salto de ganancia de la SI que no se va. Se parte de FD con la SIC en régimen:
      - **Salto durante el silencio de la VS1.** +6 dB con SIR_in de −24 y −10 dB, y +3 dB con −24 dB: el control dispara y la fase HD mide el SIR_in nuevo (±1 dB).
        - Desde −24 dB queda en −27 o −30 dB, bajo el gate de −24 dB: **el enlace sigue en HD, con 0 vueltas a FD en 10 s**.
        - Desde −10 dB con +6 dB queda en −16 dB, sobre el gate: vuelve a FD **una sola vez**, con un MCS ≤ 6, y el control no dispara de nuevo en las 60 VS1 siguientes.
        - La prueba falla si el enlace alterna FD/HD. Con la regla anterior (volver siempre) tiene que verse FD por debajo del gate.
      - **Salto a mitad de intervalo entre dos VS1.** El control de profundidad **no** lo ve: en la VS1 siguiente la referencia ya incluye el salto. Se exige lo que hacen los mecanismos que ya están: si el control cae, vence el timeout de 24 tramas y el enlace se rearma en HD pasando por el gate; si no cae, sigue en FD con el MCS que da el SINR medido, sin palabras de control falsas. Referencia [V `ESQ/ia18/medio18.py`, `logs/medio18.txt` y `medio18b.txt`, 8 semillas por punto y lado]:

        | SIR_in antes | Salto | Hasta la VS1 siguiente (Ĥ_SI vieja): control / datos | Después (Ĥ_SI nueva): control / datos | Qué tiene que pasar |
        |---|---|---|---|---|
        | −24 dB | +6 dB | 0 % de palabras | ≤ 1.4 % de palabras | timeout → HD; el gate no deja volver |
        | −24 dB | +3 dB | ≤ 2 % de palabras | 98 %, 11 dB / 8 a 9 dB | timeout → HD si faltan ≥ 24 tramas para la VS1; si no, sigue en FD a −27 dB, en el piso medido del control |
        | −10 dB | +6 dB | 35 a 73 %, rachas de ≤ 14 tramas / −9.8 dB | 100 %, 12.7 dB / 9.9 dB | sigue en FD; los datos se pierden hasta la VS1 siguiente (≤ 151 ms) |
        | −10 dB | +3 dB | 100 %, 10 a 12 dB / −2.3 dB | 100 %, 24 dB / 22 dB | ídem |
        | +10 dB | +6 dB | 100 % / 10 dB | 100 % / 33 dB | sigue en FD |

        Las cifras de "después" son del Gateway en +10 y −10 dB, y de los dos lados en −24 dB. **Queda declarado:** en el caso de −24 dB y +3 dB el enlace puede seguir en FD 3 dB bajo el gate sin que nada lo avise, con ~2 % de las palabras de control perdidas. No se agrega un mecanismo para eso.
    - **Requerido (Ĥ_SI nueva en T_on):** con retardos""")
# --- Prueba 18
tramo("Con un Cliente que ignora la regla (sigue transmitiendo), al final","\n","""Con un Cliente que ignora la regla (sigue transmitiendo), **(§30-5)** al final de la extensión el Gateway dispara **D1 directo**: Formato A en el DL j+14 y evacuación ≤ 277.0 ms (N = 6: DL j+16, ≤ 281.3 ms), sin pasar a HD ni repetir la VS1. En el primer caso se exige una captura válida en ≤ 8 tramas + 4 tramas desde el inicio de la VS1 programada, y que la VS1 siguiente del calendario no se mueva.""")
linea("  - **Evacuación:** con la VS1 contaminada por un Cliente que ignora el calendario","  - **Evacuación con la VS1 contaminada:** el caso de extensión sin éxito de arriba (§30-5).")
linea("- **(v10) Vuelta a FD sin oscilación (R10-5):**","""- **(R11-5, §30-5) Vuelta a FD sin oscilación, con salto.** Cada extensión fallida termina en D1 en ≤ 277.0 ms y el enlace arranca en HD en el canal nuevo. Se corren 60 s y 10 min (referencia `ESQ/ia18/tope18.py`):
  - **Cliente que nunca calla en FD:** H = 70, 140, 280 y 560 ciclos, nunca menos, aunque cambie el canal. El 5.º salto deja FD deshabilitado en ≤ 6 s, con el evento `fd_deshabilitado`. **Exactamente 5 saltos en 60 s y en 10 min**, y el enlace sigue entregando datos en HD. En HD, 0 VS1 marcadas, también con 10 y 50 % de DL perdidos.
  - **Cliente que falla 1 de cada 11 VS1 FD:** 5 saltos y FD deshabilitado en ≤ 14 s.
  - **FD deshabilitado** se conserva en un salto por un primario y en un Targeted Rendezvous, y solo lo quita el rearme manual, que pone n = 0.
  - **Cliente que cumple, 24 h simuladas** con Pfa de 10⁻⁴ por VS1: nunca llega al tope (referencia: n máximo 2).
  - **Cliente que falla 1 de cada 31:** se reporta, sin exigir (referencia: 119 saltos en 10 min, sin llegar al tope).
  - **Cliente que cumple:** 0 saltos por esta causa y FD en ≥ 99 % del tiempo.
  - **Cliente que también contamina en HD** (UL sin DL, o fuga con L_DC > 20 dB y la CNN en libre): al 3.er evento en HD sin 30 VS1 HD limpias seguidas entre medio, el Gateway deja de emitir en ≤ 277 ms desde la VS1 programada, no entra en Targeted Rendezvous y emite `enlace_detenido_contaminacion`. Con un Cliente que contamina siempre, ≤ 3 saltos antes del cese.
  - **n sobrevive** al salto y a un Targeted Rendezvous intermedio. Un salto por un primario no cambia n ni corta la racha. Cada 30 VS1 FD limpias seguidas bajan n en 1.
  - La prueba falla si se quita la espera: tiene que verse ~200 saltos en 60 s.""")
linea("- **(v10; cifras de la v14) VS1 HD en j+18","- **(§30-5) Retirada** la prueba de la VS1 HD en j+18 (R10-7, R12-2): ese camino ya no existe. Se verifica que después de una extensión fallida no hay ninguna VS1 HD en A.")
linea("- **(v12; cifras de la v14) Latencia de proceso:**","- **(v12, cifras de §30-5) Latencia de proceso:** todo el modelo de eventos de la evacuación se corre con L_p = 0.10, 0.62, 4.40, 4.41, 6.69 y 8.71 ms. Con 4.40 el máximo es 294.2 ms; con 4.41, 298.5 ms; con 6.69 (N = 6) y 8.71 ms (N = 4 y HD) sigue < 300 ms, y con 6.70 y 8.72 ms la prueba tiene que ver ≥ 300 ms (referencia `ESQ/ia18/evac18.py`). En la migración a GNU Radio se mide L_p real, desde la última muestra de la captura hasta el Formato A en el modulador, y tiene que quedar **≤ 4.40 ms en el p99**.")
rep("durante los ciclos j..j+22 de una evacuación","durante las tramas j..j+22 de una evacuación")
rep("dispara D1 (no hay VS1 HD) y la evacuación queda ≤ 289.9 ms;","dispara D1 directo y la evacuación queda **≤ 281.3 ms** (§30-7);")
rep("con el modelo de eventos de `ESQ/ia17/tr17.py`.","con el modelo de eventos de `ESQ/ia18/tr18.py`.")
rep("(f) Un solo canal libre en toda la banda, el 51, fuera de L_C y L_G.","(f) Un solo canal libre en toda la lista fija, el último (50 por defecto), fuera de L_C y L_G.")
linea("  - **Requerido, sin pérdidas y con Pfa 0:**",lambda l:"  - **Requerido, sin pérdidas y con Pfa 0:** TTR máximo según la columna \"Exigido\" de la tabla única de §9.2 (d): ≤ 230 ms (T1), ≤ 560 ms (T2), ≤ 3.1 s (T3), ≤ 58 s (T6). Con pérdidas o Pfa > 0 se reportan p99 y máximo observado, sin cota (§30-10).")
rep("canal libre y audible en 14-51;\n","canal libre y audible en la lista fija;\n    - ningún nodo emite ni confirma en un canal fuera de la lista configurada (37 y 51 por defecto), y los dos nodos rechazan arrancar con listas distintas en la prueba (§30-4);\n")
linea("  - **Encuentro parcial (R16-9):**",lambda l:l+"\n    - **(§30-3)** Se borran todos los UL después del 1.º: el Gateway sigue emitiendo, a los 12 ciclos sin UL (sin contar VS1) deja de emitir y recorre desde la fase 1. El Cliente no da el enlace por hecho antes del 6.º ciclo seguido. Con 30 % de pérdidas, los dos terminan encontrándose en el 100 % de los casos con un canal libre y audible.")
linea("  - **Exclusión respecto de A (R16-10):**",lambda l:"  - **Exclusión respecto de A (R16-10, §30-1):** la confirmación de un X mantiene la exclusión por tramo respecto de A hasta t_DL + (12 + ciclos excluidos) ciclos + T_off; en HD, (14 + d) ciclos + T_off. Un X con el alias de A en un tramo (k = 4: alias a +5.57 MHz) y un NTSC de −8 dB no se libera antes. Se inyectan los casos de la tabla de §9.2 (d), y en cada uno el Cliente silencia su TX en el instante indicado (±1 ciclo). **Caso nuevo: VS1 HD más una D0 de d = 3, 4 y 16: 77.5, 81.8 y 133.5 ms.** Con los 75 y 99.1 ms fijos, la prueba tiene que ver una confirmación con el Cliente todavía en A.\n  - **Exclusión respecto del último X (§30-6):** el Cliente decodifica una ráfaga de 20 ms y habilita su TX en X; la captura del canal siguiente no empieza antes de que lo silencie (T_off de 1.05 y 4.31 ms), salvo que la geometría no excluya ese canal. Ídem después de una estancia de 300 o 600 ms.")
rep("en la VS1 FD, R8-4 (extensión y, si sigue, HD),","en la VS1 (FD o HD), R8-4 (extensión y, si falla, **(§30-5)** D1 directo),")
rep(" En la VS1 HD después de una extensión sin éxito, D1 (R12-2)."," ")
rep("latencia de proceso L_p ≤ 4.42 ms y D1 con una VS1 HD marcada (R12-2),","latencia de proceso L_p ≤ 4.40 ms (R14-6; la D1 con una VS1 HD marcada de R12-2 se retira, §30-5),")
# --- §14
linea("| MT-12 (v16) |","| MT-12 (v16) | **(§30-6, corrige la redacción anterior)** Fuga del Cliente en A hasta (14 + d) ciclos + T_off después de t_DL: la cubren la exclusión por tramo respecto de A (R16-10) y la guarda L_DC. Fuga del Cliente **en X** durante un encuentro parcial: **ni la exclusión respecto de A ni L_DC la cubren**, porque al capturar el canal siguiente X no es A y no está en el centro. La cubre la misma exclusión respecto del último X visitado. Nivel estimado de ~20 dB, sin medir |\n| Canales 37 y 51 | **(§30-4)** Fuera de la lista fija, del Top 4 y de L_G hasta la respuesta del MTC. Si se autorizan, se agregan a la configuración de los dos nodos: con 38 canales D_F sube a 1.49 s y T6 a ~62 s |\n| Saltos por extensión fallida | **(§30-5)** Con la espera de R11-5, un Cliente que nunca calla en FD salta 5 veces y a los ~6 s queda en HD, con FD deshabilitado hasta el rearme manual y aviso al operador (`fd_deshabilitado`). **Queda:** uno que falla menos de 1 de cada 30 VS1 no llega al tope y salta hasta ~12 veces por minuto. Se vigila con `extension_fallida`. Si también contamina en HD, el Gateway deja de emitir al 3.er evento y avisa al operador. Un par TVWS ajeno con la misma numerología, presente en 3 canales seguidos, también llevaría al cese |")
rep("el resto de la tabla de evacuación (peor caso 298.5 ms).","el resto de la tabla de evacuación (peor caso 298.5 ms en la v15; 294.2 ms desde §30).")
# --- §29
rep("Una sola, con el peor caso explícito: **298.5 ms** (contaminación sin éxito de la extensión) |","Una sola, con el peor caso explícito: 298.5 ms al cierre de la v16; **294.2 ms desde §30-5** |")
rep("≤ 11.9 s sin canal común; 61.2 s en el peor caso.","≤ 11.9 s sin canal común; 61.2 s en el peor caso (lista de 38 canales; cifras vigentes en §30).")
rep("la aplica con 75 y 99.1 ms |","la aplica con 75 y 99.1 ms; corregido en §30-1 |")
rep("| Hasta t_DL + 75 / 99.1 ms (R16-10) |","| Hasta t_DL + (12 + ciclos excluidos) ciclos + T_off (R16-10, §30-1) |")
T=T.rstrip("\n")+"""

---

## 30. Correcciones tras la verificación

La v16 quedó confirmada sin bloqueantes, con 10 menores (evidencia del verificador en `/tmp/claude-1000/s/890697729072/scratchpad/verif17/`). Están corregidos en el texto de esta misma versión. Evidencia mía en `ESQ/ia18/`, con semillas nuevas (bases 1801, 18100, 18200, 18300 y 18400).

| Punto | Corrección | Dónde | Evidencia |
|---|---|---|---|
| 1. Exclusión respecto de A | Siempre (12 + ciclos excluidos) ciclos + T_off; en HD, (14 + d) ciclos + T_off: 77.5 / 81.8 / 133.5 ms con d = 3 / 4 / 16. Sin valores fijos | R16-10; §9.2 (d); Prueba 18 (caso nuevo) | [C]; [V] `tr18.py` la aplica con d de 0 a 8 y con d = 16 (`tr18_9.txt`) |
| 2. Vuelta a FD tras el control de profundidad | Gate de §9.6 con el SIR_in medido en la fase HD; si no cumple, se queda en HD | §9.3 paso 5; criterio 14 (salto persistente y salto a mitad de intervalo) | [V] `medio18.py`: un salto a mitad de intervalo no dispara el control; lo que pasa en cada punto está en la tabla del criterio 14. **La secuencia completa disparo → HD → gate → FD no está simulada** |
| 3. Encuentro parcial | Gateway: se queda con el 1.er UL, lo da por hecho con 2 seguidos y con 12 ciclos sin UL recorre de nuevo (lo que supuso el verificador). Cliente: da el enlace por hecho con 6 ciclos seguidos | R16-9; §9.2 (d); Prueba 18 | [V] `tr18_12.txt`, `tr18_13.txt` (30 % de pérdidas): 0 casos sin encuentro |
| 4. Lista fija | De configuración, igual en los dos nodos, solo canales autorizados: 14-36 y 38-50 por defecto. D_F = 1.41 s | R16-8; §9.2 (d); §12.3; §14; Prueba 18 (f) | [V] T6 = 56.1 s (61.2 s con 38 canales) |
| 5. Evacuación | Extensión fallida con N = 4: D1 directo, 277.0 ms. Peor caso del diseño: 294.2 ms. Se retiran la VS1 HD en j+18 y la regla de R12-2. **La espera de R11-5 se mantiene** (la primera redacción de este punto la retiraba): después del salto el enlace arranca en HD en el canal nuevo y espera H = 70·2^n ciclos antes de FD; n es del par de nodos. **En el tope de n, FD queda deshabilitado hasta el rearme manual y se avisa al operador; HD sigue.** Con 3 eventos en HD, cese y aviso al operador. Límite de L_p para < 300 ms: 8.71 ms (N = 4 y HD) y 6.69 ms (N = 6); el requisito sigue en 4.40 ms | §9.2 (VS1 contaminada, punto 8, L_p, tabla única), R13-2, R11-4, §9.3, Prueba 18, §12.3, §14 | [C] `evac18.py`; coincide con el verificador en las 12 filas. [V] `tope18.py`: el que nunca calla y el que falla 1 de cada 11, 5 saltos y HD fijo a los 5.7 y 13.2 s; el que cumple, 0 de 2000 corridas de 24 h llegan al tope. El que falla 1 de cada 31 no llega nunca (119 saltos en 10 min) |
| 6. Fuga del Cliente en X | Misma exclusión respecto del último X visitado; t_c pasa de 36.5 a 36.6 ms | §9.2 (d); §14 MT-12; §12.3; Prueba 18 | [V] `tr18.py` la aplica en las 15 condiciones |
| 7. N = 6 sin éxito | 281.3 ms, no 289.9 | Prueba 18 | [C] `evac18.py` |
| 8. Restos | §9.3 paso 5 sin "el primer ρ"; R11-4 sin 285.7 / 290.0, solo 294.2 ms | §9.3, §9.2 | Texto |
| 9. Criterio 3 | Promedio de ≥ 8 VS1 seguidas por punto | §13.1 | [V] `crit3.txt`: ≤ 1.87 dB con 8; 4.0 dB con 1 |
| 10. TTR con pérdidas | Rotulados como máximos observados, no cotas | §9.2 (d); Prueba 18 | [V] 260 s en mi modelo con Pfa 5 % (312 s con 18 %); 288 s en el del verificador |

**Encontrado al corregir:** la exigencia de T5 ("una vuelta de la lista fija") era menor que el propio máximo simulado. Pasa a timeout + 240 ms + 10·D_C + p·D_F.

**Tabla de evacuación vigente:** 259.8 (nominal) / 281.3 y 285.6 (confirmación FD) / 272.7 y 277.0 (confirmación HD) / 268.4 a 277.0 (extensión con éxito) / **277.0 (extensión fallida)** / 294.2 (R11-4) / N = 6: 264.1, 289.9 y 294.2, 272.7 a 281.3, 281.3 / 163.8 (balizas).

**Qué sigue sin simular:** lo listado en §29, más la secuencia completa del punto 2 y la disponibilidad de destinos confirmados durante los saltos seguidos del punto 5 (`back18.py` y `tope18.py` suponen que siempre hay uno).
"""
# --- 8 ajustes de texto de la comprobacion final
V="`/tmp/claude-1000/s/890697729072/scratchpad/verif18/"
rep("| timeout → HD; el gate no deja volver |","| Si faltan ≥ 24 tramas para la VS1: timeout → HD, y el gate no deja volver. Si faltan menos (~36 % de los saltos): **sigue en FD con ≤ 1.4 % del control** |")
tramo("**Queda declarado:** en el caso de −24 dB y +3 dB","\n","**Queda declarado:** desde −24 dB, con un salto de +3 a +6 dB que cae a menos de 24 tramas de la VS1 (~36 % de los casos), el enlace puede seguir en FD bajo el gate sin que nada lo avise. Control perdido después de la VS1: ~2 % con +3 dB, ~17 % con +4, 35 a 41 % con +4.5, 68 % con +5 y ≥ 98.6 % con +6 (verificador, "+V+"medio_v.txt` y `racha_cab.txt`). No se agrega un mecanismo para eso.")
rep("Si también contamina en HD, el Gateway deja de emitir al 3.er evento y avisa al operador. Un par TVWS","Si también contamina en HD, el Gateway deja de emitir al 3.er evento y avisa al operador, **salvo que contamine menos de 1 de cada 30 VS1**: las rachas de 30 limpias ponen m = 0, no hay cese y salta ~13 veces por minuto también en HD (verificador, "+V+"tope_v.txt`). Un par TVWS")
linea("| Saltos por extensión fallida |",lambda l:l+"\n| Fuga del Cliente solo en FD | **(§30-13)** Un Cliente que calla sus UL pero no silencia el TX en la VS1 FD, con fuga de L_DC > 20 dB y la CNN en libre, da A no libre por la guarda y dispara D1 por la confirmación de R12-3. No es una extensión fallida ni un evento en HD: **no sube n ni m, así que no tiene espera ni tope**, y se repite en cada sesión FD mientras siga el defecto. La evacuación se cumple (≤ 285.6 ms con N = 4). Queda declarado, sin mecanismo. MT-12 dice si la fuga llega a 20 dB |")
linea("  - **Cliente que también contamina en HD** (UL sin DL",lambda l:l+" **Excepción (se reporta, sin exigir):** si contamina 1 de cada 31 VS1 no hay cese (referencia: ~127 saltos en 10 min).\n  - **Fuga del Cliente solo en FD (§30-13):** UL callado y TX sin silenciar en la VS1 FD, L_DC > 20 dB y CNN en libre; en HD, limpio. Cada D1 sale por R12-3 en ≤ 285.6 ms (N = 4), y n y m no cambian. Se reportan los saltos en 60 s, sin exigir un máximo.")
rep("con d = ciclos de las D0 que cayeron en la ventana. No hay valores fijos.","con d = ciclos de las D0 que cayeron en la ventana. No hay valores fijos. **(§30-14) El timeout del Cliente vence al inicio del 12.º DL esperado** (sin contar los excluidos), y ahí empieza T_off. Si venciera al final de ese DL, el Cliente silenciaría 2.08 ms más tarde que este límite y podría solapar la captura.")
linea("4. **Enlace caído:** 12 ciclos",lambda l:l+" **(§30-14)** El plazo vence al **inicio** del 12.º DL esperado (HD) o de la 24.ª trama DL (FD), no al final.")
linea("| R8-4 |","| R8-4 | **VS1 contaminada:** extensión del silencio DL de hasta 8 tramas (17.2 ms); **(§30-5)** si falla, D1 directo. **N = 1.** Cifras vigentes: **277.0 ms** en este caso (281.3 con N = 6) y 294.2 ms en el peor caso del diseño (tabla única de §9.2). Historia: vuelta a HD, con ≤ ~276 ms (v8), ≈ 289 (v9), 289.9 (v10) y 298.5 ms (v16 antes de §30) | §9.2 |")
rep("con 18 % el p99 del TTR pasa de 0.31 a 0.38 s en el caso nominal","con 18 % el p99 del TTR pasa de 0.20 a 0.36 s en el caso nominal, sin pérdidas")
rep("    - **Exclusión respecto del último X (§30-6).**","    - **Exclusión respecto de todo X cuyo límite no venció (§30-6).**")
rep("El Gateway aplica al canal siguiente las mismas reglas (R12-1 y exclusión por tramo), con X en el lugar de A, hasta:","El Gateway aplica a cada canal que captura las mismas reglas (R12-1 y exclusión por tramo), con X en el lugar de A, para **todo X en que emitió y cuyo límite no venció** (puede haber más de uno). El límite de cada X es:")
rep("La misma exclusión respecto del último X en que emitió (§30-6)","La misma exclusión respecto de todo X en que emitió y cuyo límite no venció (§30-6)")
rep("(respecto de A y del último X)","(respecto de A y de todo X cuyo límite no venció)")
rep("T_off y respecto del último X; lista fija","T_off y respecto de todo X cuyo límite no venció; lista fija")
rep("  - **Exclusión respecto del último X (§30-6):**","  - **Exclusión respecto de todo X cuyo límite no venció (§30-6):**")
rep("La cubre la misma exclusión respecto del último X visitado.","La cubre la misma exclusión respecto de todo X cuyo límite no venció.")
rep("Misma exclusión respecto del último X visitado;","Misma exclusión respecto de todo X cuyo límite no venció;")
rep("      - p es la posición (1 a 36)","      - **(§30-18) El TTR termina cuando el Gateway recibe el 2.º UL en ciclos seguidos** (encuentro hecho, §30-3). Hasta que los dos nodos dan el enlace por hecho pasan ~17 ms más sin pérdidas (4 ciclos: el Cliente pide 6 seguidos). Con 30 % de pérdidas ese tramo pesa: la mediana de T1 pasa de 0.24 a 0.77 s (verificador).\n      - p es la posición (1 a 36)")
rep("\n**Encontrado al corregir:** la exigencia de T5","""
**Ajustes de texto de la comprobación final** (la versión corregida quedó confirmada, sin bloqueantes; evidencia del verificador en """+V+"""`). Ninguno cambia reglas. La numeración sigue la de arriba.

| Punto | Ajuste | Dónde | Evidencia |
|---|---|---|---|
| 11. Salto a mitad de intervalo, −24 dB y +6 dB | El timeout solo vence si faltan ≥ 24 tramas para la VS1; si no (~36 %), sigue en FD con ≤ 1.4 % del control. Lo declarado se amplía a +3..+6 dB | Criterio 14 | `medio_v.txt`, `racha_cab.txt` |
| 12. Cese al 3.er evento en HD | No vale si el Cliente contamina menos de 1 de cada 30 VS1: ~13 saltos por minuto también en HD | §14; Prueba 18 | `tope_v.txt` (127 saltos en 10 min) |
| 13. Fuga del Cliente solo en FD | D1 por R12-3 sin subir n ni m: sin espera ni tope. Declarado, con caso nuevo | §14; Prueba 18 | Verificador |
| 14. Instante del timeout | Vence al inicio del 12.º DL esperado; al final habría solapes de ~2.08 ms | §9.2 (enlace caído y exclusión respecto de A) | [C] un slot DL = 2.08 ms |
| 15. R8-4 | 277.0 ms en ese caso y 294.2 ms en el peor del diseño, no 298.5 | §0.2 | `evac_v.txt` |
| 16. p99 del TTR con Pfa 18 % | De 0.20 a 0.36 s, no de 0.31 a 0.38 | §12.3 | [V] `tr18_1.txt`, `tr18_11.txt` |
| 17. Exclusión en X | "Todo X cuyo límite no venció" en vez de "último X". Es lo que ya hace `tr18.py` | §9.2 (d), R16-10, §12.3, §14, Prueba 18 | Texto |
| 18. Fin del TTR | Con el 2.º UL seguido en el Gateway; +17 ms hasta que los dos dan el enlace por hecho. Con 30 % de pérdidas, la mediana de T1 pasa de 0.24 a 0.77 s | §9.2 (d) | Verificador |

**Encontrado al corregir:** la exigencia de T5""")
open("ESPEC_v16.md","w").write(T)

s=open("mk_v16b.py").read(); fin='open("ESPEC_v16.md","w").write(T)'
assert s.count(fin)==1 and s.rstrip().endswith(fin)
s=s.replace(fin,r'''# --- 8 ajustes de texto de la comprobacion final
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
'''+fin)
open("mk_v16b.py","w").write(s)

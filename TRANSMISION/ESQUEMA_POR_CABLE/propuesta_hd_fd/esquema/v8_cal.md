1. **Calendario de VS1 (R8-1, reemplaza el de la v7):** las UL j+1..j+4 de cada VS1. El calendario **no viaja en ningún mensaje**: es una regla determinista sobre el campo `fase_vs1` de la cabecera PHY (§4), que el Gateway pone en **todos** sus DL y el Cliente aprende de cada DL cuya cabecera pasa el CRC.
   - `fase_vs1` (7 bits) = número de tramas FD (medios ciclos de 13230 muestras) desde el inicio de la trama de este slot hasta el inicio de la próxima VS1 (la primera trama DL omitida, j). Valores 1..126; **127 = sin VS1 programada**; 0 no se usa (no hay DL en una trama de VS1). En HD el campo cuenta igual (medios ciclos), así un mismo Cliente lo lee en los dos modos. En el UL va en 0 y el Gateway lo ignora.
   - **Por qué 7 bits y en tramas, no en ciclos.** La VS1 FD se repite cada 70 tramas (35 ciclos): ⌈log2 70⌉ = 7 bits. Contar en ciclos (6 bits, 0..35) dejaría al Cliente sin saber si un DL es la trama par o la impar del ciclo, y una VS1 corrida una trama contamina el silencio. 7 bits cubren hasta 126 tramas (271 ms) por si se alarga el período de la VS1.
   - **Regla del Gateway:** VS1 cada 70 tramas desde una trama par, con período y fase fijos durante toda la sesión FD. La única excepción es la extensión por contaminación (abajo). Cualquier otro cambio exige volver a HD.
   - **Regla del Cliente:** guarda la fase de la última cabecera DL válida y la avanza con su contador de tramas (la rejilla por muestras ya existe; deriva ≈ 0.05 muestras por ciclo, §1.2). Si una cabecera nueva no coincide con la fase avanzada, toma la nueva y cuenta un evento `fase_incoherente` (se registra; no ocurre si el Gateway cumple su regla).
   - Ni las D0 ni ningún otro formato tocan el calendario (R8-2).
2. **Contador sin confirmar → regla HD (R8-3).** El Cliente solo aplica "UL en todas las tramas" si decodificó una cabecera DL con `fase_vs1` ≠ 127 en alguna de sus **últimas N_conf = 4 tramas DL esperadas** (no cuentan las tramas DL de una VS1 o VS2 programada). Si no, vuelve a "**UL k+1 solo tras DL k**" (la regla de la v6 en FD, que es la de HD llevada a tramas) hasta la siguiente cabecera válida. Al habilitar FD arranca en esta regla.
   - **Por qué N_conf = 4** (2 ciclos, 8.6 ms): fija cuánto puede seguir transmitiendo un Cliente que ya no decodifica DL, y con eso el largo de la extensión de una VS1 contaminada (abajo). Un N_conf menor haría caer en la regla de respaldo con pérdidas cortas de DL, sin ganancia, porque la fase avanzada no se equivoca mientras la rejilla esté enganchada. Los huecos propios que genera la regla de respaldo ya no son un riesgo para la SIC: la red del bin DC sostiene el control con huecos de hasta 231 tramas (verificador, `verif8/logs/largo250_*`).
3. **VS2** anunciadas con D0 (abajo, "UL en una VS2 de FD").
4. **Enlace caído:** 12 ciclos = **24 tramas** sin DL válido fuera de VS1/VS2 (el mismo timeout de campo). El Cliente deja el TX habilitado sin tramas, con la red de seguridad del tono activa (§9.3, paso 5), y al volver a detectar el DL pasa por la secuencia de arranque (HD y re-estimación) antes de volver a FD.

**VS1 contaminada (R8-4).** El Gateway busca el preámbulo UL en la ventana de cada VS1 (su RX1 decodifica igual).

- Si lo detecta, **no** toma la captura. Sigue sin DL (extensión) hasta juntar 4 tramas seguidas sin UL (33 290 muestras de silencio común), con un máximo de **8 tramas adicionales (17.2 ms)**. El máximo sale de N_conf: un Cliente que no decodifica las cabeceras DL deja de transmitir, a más tardar, 4 tramas DL después de la última. Con 4 tramas más de silencio se completa la VS1.
- Si la extensión da el silencio, la captura es válida y el calendario no cambia (la VS1 siguiente sigue en j + 70).
- Si la VS1 sigue contaminada al final de la extensión (un Cliente que no cumple la regla), el Gateway **vuelve a HD** y hace la VS1 en HD, donde es implícita (omite un DL y el Cliente calla por "UL k solo tras DL k"). **N = 1 VS1 contaminada.**
- **Por qué N = 1, con la cota de evacuación** [C, `arquitectura_enlace_datos.md` §2.5]:

  | Caso | Evacuación (peor) |
  |---|---|
  | Nominal: hasta 150.7 ms a la VS1 + captura y decisión + pre-anuncio del Formato A (A × 20 = 86.1 ms) | ~250 ms |
  | VS1 contaminada, extensión de 8 tramas | ~250 + 17.2 ≈ **267 ms** |
  | Extensión sin éxito, vuelta a HD y VS1 en HD (≈ 2 ciclos) | ≈ 267 + 8.6 ≈ **276 ms** |
  | Esperar la VS1 FD siguiente (equivale a N = 2) | ≈ 250 + 150.7 ≈ **400 ms** |

  El objetivo es < 300 ms, así que N = 1 con extensión es lo máximo que cabe. Si se toleraran 2 VS1 contaminadas, el canal activo (que por R7-5 y R8-6 solo se evalúa en VS1) quedaría sin sensar ~300 ms.
- Con las reglas R8-1 y R8-3 bien implementadas, un Cliente que decodifica cabeceras conoce la VS1 a la trama, y uno que no las decodifica deja de transmitir. La contaminación solo aparece por un error de implementación o de rejilla, y la Prueba 18 la inyecta a propósito (§13.3).

**UL en una VS2 de FD (R8-5, aplica R7-6 a la D0).** La D0 (subtipo 00) da el ciclo de inicio c_i y la duración d en ciclos, y se ejecuta al inicio del DL 2c_i, como el Formato A.

- El Gateway no transmite los DL 2c_i .. 2(c_i+d)−1.
- El Cliente no transmite los UL **2c_i−1 .. 2(c_i+d)−1**. El UL 2c_i−1 se solaparía con el DL 2c_i, y el UL 2(c_i+d)−1 se mete en la VS2 con su primera mitad. Este rango es el mínimo.
- **Margen por la confirmación:** el `ConfirmadorControl` acepta las dos recepciones de la D0 con ±1 ciclo, así que el Cliente puede ubicar c_i un ciclo antes o después. Por eso calla además un ciclo a cada lado: **UL 2c_i−3 .. 2(c_i+d)+1**. Cuesta 4 tramas UL por VS2, y a cambio ninguna lectura de una VS2 se contamina por esa ambigüedad. Vuelve a transmitir en el UL 2(c_i+d)+2.
- El Gateway descarta toda captura VS2 en la que detecte preámbulo UL (no la re-intenta en la misma VS2, que es de canales que no son el activo).
- Las tramas DL de una VS2 no cuentan para N_conf ni para el timeout.
- El `PlanificadorControl` no programa una VS2 que se solape con una VS1 del calendario.

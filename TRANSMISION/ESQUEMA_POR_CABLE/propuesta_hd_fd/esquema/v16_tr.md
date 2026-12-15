  - **(v16, R16-5 a R16-11; reemplaza el punto de R15-1 entero) Targeted Rendezvous** (coherente con `README.md` §7.4). Tres fases y un respaldo de vivacidad. No necesita reloj común ni alineación de fase.
    - **Constantes.**

      | Símbolo | Definición | Con T_retune = 3.6 ms y T_off + T_on = 4.313 ms |
      |---|---|---|
      | t_c | tiempo del Gateway por canal visitado: T_off + T_on + T_retune + 4.17 + L_p + 20 ms de balizas | 36.5 ms |
      | L_G | canal de arranque ∪ **todos** los canales de los Top 4 enviados en los 10 s anteriores a t_DL, sin tope | 5 a 38 canales |
      | C_G | vuelta del Gateway = \|L_G\| · t_c | 328 ms con 9 canales |
      | D_C | escucha del Cliente por canal = máx(600 ms, (n + 2)·t_c + 20 ms + T_retune), con n = canales distintos de los Top 4 que **él** recibió en esos 10 s, más el de arranque | 600 ms hasta n = 13; 717 ms con 17; 1155 ms con 29 |

      - t_DL es el instante del último DL en A. Las dos listas quedan congeladas ahí.
      - T_retune, T_off y T_on entran como constantes de configuración iguales en los dos nodos (valores de MT-09 y Prueba 4a-0).
      - El "+ 2" de D_C cubre hasta 2 canales que el Gateway envió y el Cliente no recibió.
      - Frecuencia de cambio de Top 4: con 1 versión nueva cada 5 s, n ≤ 13.
    - **Condición de encuentro (una sola pasada): D_C − T_retune ≥ C_G + 20 ms.** Mientras el Cliente escucha un canal, el Gateway pasa por él al menos una vez con una ráfaga completa de 20 ms. La v15 pedía 2 pasadas, que no hacen falta para garantizar el encuentro.
      - Con D_C = 600 ms y 9 canales, la condición se cumple hasta **T_retune ≈ 28 ms** (C_G = 547.9 ms, 595.9 ≤ 600). Con 3.6 ms sobra (352 ≤ 600).
      - La fase 1 pide más: con 20 ms de escucha por canal, el Cliente alcanza a oír un DL solo si **T_retune ≲ 13.6 ms** (20 − 4.31 − 2.08).
    - **Fase 1, Top 4 (rápida).**
      - **Gateway.** Con el TX ya silenciado, recorre su Top 4 en orden. Por cada canal X re-sintoniza los LO de RX y de TX, hace una captura de geometría VS1 de 4.17 ms y la lee con la CNN. Si X sale libre (p_X < 0.20, sin marca, L_DC ≤ 20 dB), emite balizas en X. Deja X si no recibe ningún UL a los **300 ms** y pasa a la fase 2.
      - **Cliente.** Al vencer su timeout silencia su TX y recorre su Top 4 en orden, 20 ms por canal. Después de K = 3 pasadas (240 ms) sin baliza pasa a la fase 3.
    - **Fase 2, canal de arranque.** El Gateway lo confirma y, si está libre, emite balizas ahí 600 ms. Si no recibe UL, pasa a la fase 3.
    - **Fase 3, recorrido común.** El Cliente es lento: recorre canal de arranque + su Top 4 (5 canales), D_C por canal. El Gateway es rápido: recorre L_G; en cada canal confirma y, si está libre, emite 20 ms de balizas. El encuentro está garantizado si algún canal de L_C ∩ L_G está libre y es audible. L_C ⊆ L_G mientras la copia de Top 4 del Cliente tenga menos de 10 s, porque L_G ya no tiene tope.
    - **Respaldo de vivacidad (R16-8).** Tras **N = 2 vueltas** del Cliente sin encuentro, los dos pasan a una **lista fija: canales 14 a 51 en orden ascendente**.
      - El Cliente cambia al terminar su 2.ª vuelta de la fase 3. El Gateway cambia a los 292 ms + 2·5·D_C de t_DL, con D_C calculado sobre su propia L_G (≈ 6.3 s).
      - El Gateway confirma cada canal igual que en la fase 3. El Cliente escucha D_F = (38 + 2)·t_c + 20 ms + T_retune ≈ **1.48 s** por canal. La vuelta del Gateway dura ≤ 1.39 s.
      - No hace falta que cambien a la vez: el que cambia primero ya está recorriendo, y la condición de encuentro se cumple desde que cambia el segundo.
      - Se repite sin plazo. Cubre los casos en que L_C ∩ L_G no tiene ningún canal libre y audible.
      - **Por qué N = 2:** con N = 1, 9 a 11 de 3000 casos que tenían un canal común pasan a la lista fija por pérdidas sueltas (máximo 92 s); con N = 2, 1 de 3000. Con N = 5, los casos sin canal común tardan el doble (mediana 18.1 s contra 9.1 s). Cifras con Pfa 5 % y 30 % de DL y UL perdidos.
    - **Encuentro parcial (R16-9).** El Cliente habilita su TX recién al decodificar un DL, y responde en el primer UL cuyo DL decodificó con T_on ya completo. Si el DL del ciclo siguiente no llega (los ciclos de VS1 anunciados por `fase_vs1` no cuentan), **vuelve a silenciar su TX y sigue el recorrido donde estaba**: mismo canal, misma fase y tiempo restante de escucha. No reinicia la fase 1.
    - **Balizas (R16-11).** Son la trama HD completa: DL con cabecera en cada ciclo y **VS1 de 2 ciclos cada 35 ciclos**, con `fase_vs1` en la cabecera.
      - Si esa VS1 lee el canal no libre, vale D1: como no hay destino, el Gateway deja de emitir (R13-3) y sigue el recorrido. No usa extras de confirmación, porque no hay enlace que proteger.
      - Ninguna emisión dura más de 300 ms sin una VS1 que juzgue el canal. La fila 12 de la tabla de evacuación da ≤ 163.8 ms.
      - Las ráfagas de 20 ms de la fase 3 terminan antes de la primera VS1 y llevan su propia confirmación previa.
    - **Exclusión respecto de A (R16-10).** Mientras el Cliente puede seguir en A con el TX habilitado, toda confirmación aplica R12-1 y la exclusión por tramo respecto de A. Un X excluido se re-captura después. El límite es **t_DL + timeout máximo + T_off**, que el Gateway calcula con sus propias VS1 y D0:

      | Qué cayó en la ventana del timeout | El Cliente silencia su TX en |
      |---|---|
      | Nada (FD) | 52.7 ms |
      | 1 VS1 FD con N = 4 | 61.3 ms |
      | 1 VS1 HD | 64.6 ms |
      | 1 VS1 FD con N = 6, o N = 4 más una VS2 | 70.0 ms |
      | 1 VS1 HD más una D0 de R11-4 (8 ciclos) | 99.1 ms |

      Se usan dos valores: **t_DL + 75 ms** si no hubo una D0 de R11-4, y **t_DL + 99.1 ms** si la hubo. Los ciclos de VS1 y VS2 no cuentan para el timeout, y por eso "a más tardar t_DL + 51.7 ms" (v15) era falso.
    - Si ningún canal está libre, nadie transmite, y los dos siguen recorriendo. Es lo que pide la regulación.
    - **Al encontrarse:** el Gateway, al recibir el UL, deja de recorrer y sigue en ese canal con la secuencia de arranque (HD, M = 20, Ĥ_SI).
    - **Tiempos de reconexión (TTR) desde t_DL** [V `ESQ/ia17/tr17.py`, `ESQ/ia17/logs/tr17_1..16.txt`, 3000 casos por celda, semillas nuevas]. Condición de referencia: **T_retune = 3.6 ms, T_off + T_on = 4.313 ms**, Pfa 0 y sin pérdidas. **Esta es la tabla única de TTR; §0.2k, §12.3 y la Prueba 18 la citan.**

      | Caso | TTR máximo (referencia) | T_retune = 10 ms | Pfa 5 %, 30 % de DL y UL perdidos: p99 / máx | Exigido en la Prueba 18 |
      |---|---|---|---|---|
      | T1. Destino en el Top 4 del Cliente y oído, con o sin canal de arranque libre | **189 ms** | 195 ms | 0.43 / 3.2 s (arranque ocupado: 2.9 / 6.3 s; un solo canal libre del Top 4: 3.1 / 36.5 s) | ≤ 200 ms |
      | T2. (a) El Cliente no oye X, o (b) Top 4 desactualizado; arranque libre | **441 ms** | 453 ms | 0.76 / 7.9 s | ≤ 460 ms |
      | T3. (a) o (b), más (c) arranque ocupado, con un canal común audible | **2.96 s** | 2.88 s | 3.0 / 8.9 s | ≤ 3.1 s |
      | T4. T3 con L_G de 13 / 17 / 29 canales | **3.03 / 3.64 / 5.66 s** | — | — | ≤ 292 ms + 5·D_C |
      | T5. Sin ningún canal común libre y audible en L_C ∩ L_G (lista fija) | **11.9 s** (mediana 7.9 s) | 14.4 s | 14.5 / 20.9 s | ≤ 292 ms + 10·D_C + una vuelta de la lista fija |
      | T6. **Peor caso: un solo canal libre en la banda, el 51, el último de la lista fija** | **61.2 s** (67.0 s con L_G de 29) | 71.2 s | 174 / 230 s | ≤ 68 s |
      | Ningún canal libre | sin reconexión y sin emisión | ídem | ídem | nadie emite |

      - **0 casos sin encuentro** en las 16 condiciones corridas, siempre que existiera un canal libre y audible en 14-51.
      - Con las reglas de la v15 (D_C fijo en 600 ms, sin respaldo) y L_G de 29 canales, la misma simulación da TTR de hasta 114 s y **nunca** se encuentran los casos T5 y T6.
      - **T_retune de 28 ms** (límite de la condición de una pasada): la fase 1 deja de servir (T1 sube a 518 ms con arranque libre y a 3.5 s con arranque ocupado) y T6 llega a 100 s.
      - **Pfa de la captura de confirmación de 18 %** (la de los umbrales actuales en VS1): T1 tiene p99 de 0.38 s y máximo de 2.8 s (arranque ocupado: 2.9 y 5.9 s); T3, máximo de 6.1 s. Con 30 % de pérdidas además, 1 a 20 de 3000 casos con canal común caen a la lista fija. De ahí el pedido a IA de Pfa ≤ 5 % (§12.3).
      - **No simulado:** la lectura de la CNN dentro del recorrido (entra como Pfa independiente por captura), un primario que aparece durante una baliza, y la diferencia de relojes entre nodos durante una vuelta de la lista fija (con ±25 ppm son ~1.5 ms por minuto).

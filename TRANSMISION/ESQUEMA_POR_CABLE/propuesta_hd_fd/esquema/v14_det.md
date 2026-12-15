**(v10, R10-1 y R10-2; reglas de uso reemplazadas en la v11 por R11-1 y generalizadas en la v12 por R12-1, R12-3 y R12-4) Detector de contaminación por UL en las capturas de sensado.** El detector de energía de la v9 confundía un primario con contaminación (`verif10/det/det10_resumen.txt`). La v10 lo cambió por el detector por CP, la v11 corrigió cómo se usa la marca y la v12 extiende la máscara a toda emisión propia.

**(v12) Regla de uso de las capturas: tres reglas.** La CNN no es monótona entre canales: con contenido fuerte en un canal, un vecino con un primario débil se lee libre (B1 de las rondas 11 y 12). Por eso ninguna regla depende de la Pd del detector.

- **(a) Máscara de emisión propia (R12-1; reemplaza la máscara de A de R11-1 y la exclusión por alias de R10-3).**
  - **Posiciones de emisión propia** de una captura: toda imagen **f_A + m·18.432 MHz** (m entero) cuya zona de ±3.2 MHz toque la banda de la captura [LO − 9.216, LO + 9.216] MHz. Con m = 0 es A directo, entero o parcial. Con m ≠ 0 es el alias Δ_a (§9.2, alias), y también la parte plegada de un A parcial en el borde. **"A visible"** quiere decir que alguna de estas zonas toca la captura (fracción visible > 0). Un A en ±9 MHz con fracción visible 0.43 cuenta: sin máscara, un vecino débil sale libre en 15/32 (verificador).
  - Para decidir o confirmar cualquier canal X ≠ A, los bins de cada posición ±3.2 MHz se fijan a **0 dB sobre el piso** antes de `escalar_entrada` y la CNN. El resguardo de 3.2 MHz es la ventana de decisión de A (±2.8 MHz, `MEDIA_VENTANA_CANAL_MHZ`) más dos guardas de 0.2 MHz.
  - **A directo (m = 0) se tapa siempre.** Lleva el UL remoto, la fuga propia y la remota. **Las imágenes con m ≠ 0 se tapan mientras MT-09 no muestre el alias de ese Δ bajo el piso calibrado.** Hoy MT-09 no está medido, así que se tapan siempre.
  - **(v13, R13-4) Exclusión por tramo.** Un X con **algún tramo de agregación** (`mascara_tramos`, tramos de 192 kHz) que contenga un bin tapado no se libera ni se confirma con esa captura. Sí puede quedar ocupado. La v12 lo definía por bin (±2.8 MHz), y con el adyacente k = ±1 las dos definiciones dan distinto: la zona de A llega a 2.83 MHz del centro de X y entra en su último tramo. Por tramo es lo más conservador y es lo que la CNN agrega. Efecto: el adyacente queda excluido en la VS1 centrada en X con A en +6 y en la VS2 con X en +3 y A en −3 (verificador, `verif13/misc/excl13.txt`); se decide con la VS1 de A (geometría "VS1 vecino") y con la VS2 del otro lado, que no lo excluyen. Para \|k\| ≥ 2 la cuenta no cambia: 48 de 74, igual por bin y por tramo, en las 5 geometrías.
  - A se evalúa **solo en la VS1** (R8-6), sin la máscara de (a). **(v14)** En la VS1 los dos TX están silenciados y la regla (d) es la guarda de L_DC (R14-1 y R14-4).
- **(b) Bloqueo.** Una captura marcada (por el detector o por los timestamps, regla (c)), o una VS1 con A no libre (p_A ≥ `UMBRAL_LIBRE`), **no libera ni confirma ningún canal**. Sí puede marcar canales ocupados. Ninguna captura se descarta: toda captura pasa por la CNN.
- **(c) Marca por timestamps del TX propio (R12-4).** El Gateway conoce el timestamp de cada ráfaga que entrega al TX. Si alguna muestra propia, corrida por la latencia fija del camino TX (calibrada, §14 MT-09), cae a menos de 100 µs de la captura, la captura queda marcada aunque el detector no la vea. Ver "Colocación" abajo.
- **(d) (v14, R14-1 y R14-4; reemplaza R13-1 entero) VS1 con los dos TX silenciados y guarda de L_DC.**
  1. **Silencio de los dos TX en toda VS1 (opción S).** El Gateway silencia su TX después de su último DL antes de la VS1, y el Cliente después de su último UL, por el calendario de `fase_vs1` (FD, y HD desde R14-3). La captura empieza ≥ 100 µs después de que termina el T_off del Cliente y termina ≥ 100 µs antes de que empiece el T_on del Gateway (y el del Cliente). Los dos T_on terminan antes de la primera trama que cada nodo recibe después del silencio. **"Silenciar"** es el mecanismo que elija MT-09 entre (i) atenuación máxima del TX del AD9361 con la muestra en ceros, (ii) apagado de la cadena TX del AD9361 sin apagar su sintetizador, y (iii) `bladerf_enable_module(TX, false)`. Se elige el de menor T_off + T_on que deje la fuga residual en RX2 dentro del criterio de §14. Con (iii) el LO de TX también deja de emitir, pero probablemente es el más lento. El cambio de estado se ordena con timestamps de muestra, igual que las ráfagas (R12-4).
  2. **Presupuesto** [C `ESQ/ia15/t15.py`, `logs/t15.txt`]: T_off(Cliente) + max(T_on) ≤ silencio − 4.17 ms − 2·0.1 ms.

     | Modo y largo de la VS1 | Silencio común | Presupuesto T_off + T_on | Costo de la VS1 |
     |---|---|---|---|
     | FD, N = 4 tramas (la de hoy) | 5.418 ms | **1.048 ms** | 4/70 = 5.7 % (sin cambio) |
     | FD, N = 6 tramas (variante) | 9.725 ms | 5.355 ms | 6/70 = 8.6 % |
     | HD, 1 ciclo (la de la v13) | 4.377 ms | 0.007 ms: **no entra** | 1/35 = 2.9 % |
     | **HD, 2 ciclos (v14)** | 8.683 ms | **4.313 ms** | 2/35 = 5.7 % |

     - **HD:** se omiten los DL de los ciclos c y c + 1, y el Cliente calla los UL c y c + 1 (por "UL k solo tras DL k" y por el silencio). La tabla de goodput HD de §8 baja un 3.0 % (de 9.59 a 9.31 Mbit/s en MCS 9).
     - **FD:** N = 4 si MT-09 da T_off + T_on ≤ 1.048 ms. Si no, la variante N = 6 (hasta 5.355 ms), con 2 consecuencias: (1) sin pérdidas vencen hasta 10 ACK por VS1 con una VS2 cerca (RTX redundantes que la deduplicación elimina), y la vida queda en 36 tramas ≤ 38 con D_max = 4 [V `ESQ/ia15/vida15.py`, `logs/vida_nv6_dm4.txt`]; (2) el camino de contaminación de R8-4 ya no entra con la VS1 HD en j+20 (302.9 ms), así que una extensión sin éxito dispara D1.
     - Si ningún mecanismo deja T_off + T_on ≤ 4.313 ms, la opción S se reabre.
  3. **Ninguna VS1 deja de juzgar a A.** A se lee con la CNN sin máscara, igual que en el entrenamiento.
  4. **Guarda de L_DC (R14-4), de una sola dirección.** Se mide L_DC = 10·log10(Σ_{\|f\| ≤ 0.2 MHz}(PSD − piso) / Σ_todos piso) en cada VS1 (estimador de la v13, error < 0.1 dB). **Con L_DC > 20 dB, A cuenta como no libre en esa VS1**: entra a R12-3 como p_A en [0.20, 0.95), o como emergencia si la CNN da ≥ 0.95. Nunca hace que A cuente como libre. Con S, sobre 20 dB solo puede haber:
     - un primario fuerte en A: un ISDB-Tb da L_DC ≈ SNR − 16.3 dB y un NTSC ≈ SNR − 27.8 dB, así que pasan 20 dB recién con ≳ +37 y ≳ +48 dB, donde la CNN ya da emergencia en 60/60;
     - un TX que no se silenció (el Cliente sin la cabecera con `fase_vs1`, un error de implementación o un mecanismo que no cumple MT-09).

     En los dos casos "no libre" es la lectura segura.
  5. **Qué cambia de la v13:** se retiran la máscara de ±0.5 MHz, los umbrales 30 / 45 dB, el modo HD con VS1 con el TX deshabilitado, la VS1 de medición (1 de cada 10) y "MT-09 reemplaza los umbrales". El único umbral que queda es el de la guarda (20 dB), y MT-09 no lo cambia: MT-09 verifica que la fuga residual queda 10 dB por debajo (§14).


**(v12, R12-3) Qué hace el `CognitiveEngine` con A según `clasificar_estado`.** La v11 no definía la acción para p_A en [0.20, 0.65): con un NTSC de −4 dB en A, la VS1 quedaba bloqueada en 25-30/60 sin disparar D1, y por tiempo indefinido (verificador). Regla de la v12, con el umbral por geometría de VS1:

| p_A en la VS1 | Estado (`clasificar_estado`) | Acción |
|---|---|---|
| < 0.20 | libre | Nada. La captura puede liberar y confirmar otros canales (si no está marcada) |
| 0.20 a 0.95 | ocupado o sospechoso | La captura queda bloqueada por (b). **(v13, R13-2)** Se piden **2 VS1 extra por la extensión de R8-4** (el Cliente calla por la regla "UL k solo tras DL k" en los DL omitidos; con el calendario fijo una VS1 adelantada saldría contaminada). **(v14, R14-5)** En HD el Gateway sigue omitiendo DL desde el DL j+6. En las extras el Gateway está silenciado y el Cliente no (no las conoce de antemano): su fuga la cubre la guarda de (d). Máximo de DL omitidos: 12 tramas. **D1 si A no se lee libre en 2 de esas 3 VS1**, o en **4 de las últimas 10 VS1** |
| ≥ 0.95 | emergencia | D1 inmediato (Formato A) |

- No queda ningún estado indefinido: cada VS1 con A no libre termina en D1 con la 1.ª o la 2.ª extra (**(v14)** FD: 281.3 / 285.6 ms; HD: ≤ 272.7 / ≤ 277.0 ms; tabla de evacuación), o en una VS1 con A libre, que vuelve a permitir confirmar destinos. La ventana de 10 VS1 atrapa un A que alterna.
- **(v13, R13-2) Una captura marcada nunca cuenta como libre.** Dentro de una confirmación abierta, una VS1 extra marcada cuenta como **no libre** (si el Cliente ignora la extensión, D1 sale con la 1.ª extra). Fuera de una confirmación, una VS1 marcada sigue R8-4 (extensión; si sigue marcada, HD y VS1 HD en j+18; si esa también, D1 por R12-2). **(v14)** Ninguna VS1 deja de juzgar a A (se retira el paso 4 de R13-1). Con L_DC > 20 dB, A cuenta como no libre (R14-4).
- **(v13, R13-3) D1 sin destino confirmado.** Si al disparar D1 no hay ningún destino en Top 4 con confirmación vigente (la confirmación vence a los 30 s), el Gateway **deja de transmitir en A** (TX deshabilitado) dentro del presupuesto de evacuación, y pasa a Targeted Rendezvous sobre la lista de respaldo; si tampoco hay lista, al arranque (que tiene la captura con el TX deshabilitado para confirmar canales). Nunca se queda en A esperando un destino. **Cuántos destinos hay:** hasta MT-09, por la exclusión del alias, solo son decidibles **12-15 de los 36 canales** por cada A (media 13.8; para A = 30: 16, 19, 22, 25, 28, 29, 31, 32, 35, 38, 41, 44, 47 y 50; verificador `verif13/misc/excl13.txt`). Con esa lista corta y la confirmación de 30 s, quedarse sin destino confirmado es un caso real, no teórico.
  - **(v14, R14-6) Targeted Rendezvous sin confirmación vigente** (coherente con `README.md` §7.4):
    - **Gateway.** Con el TX ya silenciado, recorre Top 4 en orden. Por cada canal X: re-sintoniza el LO de RX y el de TX a X (T_retune), hace una captura de geometría VS1 de 4.17 ms con el TX silenciado y la lee con la CNN, sin máscara. Si X sale libre (p_X < 0.20, sin marca y con L_DC ≤ 20 dB), emite balizas en X. Si no, pasa al siguiente. Por canal tarda ≈ T_retune + 4.17 + L_p ≤ 9.6 ms (con T_retune de 1 ms); los 4 canales, ≤ 38.4 ms. Si ninguno sale libre, hace lo mismo con el canal de arranque. Si el de arranque tampoco está libre, no emite: queda silenciado y repite el recorrido cada 1 s.
    - **Cliente.** Al vencer su timeout (12 ciclos, 51.7 ms) recorre Top 4 en orden, ~20 ms por canal (80 ms por pasada). Después de **K = 3 pasadas** sin baliza (240 ms) va al canal de arranque y escucha ahí. **Por qué K = 3:** la 1.ª pasada puede empezar antes de que el Gateway termine de confirmar (≤ 38.4 ms); con 3 pasadas el Cliente tiene 2 oportunidades completas sobre el canal de la baliza aunque pierda una. El Cliente nunca transmite sin haber recibido un DL, así que esperar en el canal de arranque no emite nada.
    - TTR en el peor caso con un destino libre en Top 4: 51.7 + 80 + 80 ≈ 212 ms (2 pasadas). Sin destino, por el canal de arranque: ≈ 51.7 + 240 ≈ 292 ms más la adquisición.
- En el camino degradado (VS1 HD después de una extensión sin éxito, tabla de evacuación) no hay confirmación: cualquier p_A ≥ 0.20, o la captura marcada, dispara D1 (R12-2). Ahí no hay margen para las 2 VS1 extra.
- [V `ESQ/ia13/pa13.py` y `ESQ/ia13/regla_b13.py`, 300 VS1 por punto con los dos ONNX, logs `ESQ/ia13/logs/pa_*.txt` y `regla_b13.txt`; VS1 = 35 ciclos, VS1 extra = 1 ciclo; fuga de 30 dB. **(v13)** Con las extras por la extensión (+4 y +1 ciclos) los tiempos suben a 17.2 ms en la mediana; la tabla de (d) más abajo ya los usa] Tiempo desde la 1.ª VS1 con el primario hasta D1:

  | Primario en A | `modelos_v3`: fracción libre / ocupado-sospechoso / emergencia por VS1 | D1 (`modelos_v3`) | `modelos_v3b_ens`: libre / oc.-sosp. / emerg. | D1 (`modelos_v3b_ens`) |
  |---|---|---|---|---|
  | Nada (fuga de 30 dB) | 1.00 / 0 / 0 | nunca en 10 s | 1.00 / 0 / 0 | nunca en 10 s |
  | ISDB-Tb −8 dB | 0.003 / 0.85 / 0.15 | mediana 4.3 ms, p99 4.3 ms | 0 / 0.86 / 0.14 | p99 4.3 ms |
  | ISDB-Tb −6 / −4 dB | 0 / ≤ 0.10 / ≥ 0.90 | p99 4.3 ms | 0 / ≤ 0.24 / ≥ 0.76 | p99 4.3 ms |
  | NTSC 0 dB | 0.04 / 0.96 / 0 | mediana 4.3 ms, p99 155 ms | 0 / 0.93 / 0.07 | p99 4.3 ms |
  | NTSC −4 dB | **0.41** / 0.59 / 0 | mediana 155 ms, **p99 1.07 s** | 0 / 0.91 / 0.09 | p99 4.3 ms |
  | NTSC −6 dB | **0.93** / 0.07 / 0 | 47 % en 10 s | 0 / 0.87 / 0.13 | p99 4.3 ms |
  | NTSC −8 dB | **0.997** / 0.003 / 0 | 0.1 % en 10 s | 0.02 / 0.92 / 0.06 | p99 155 ms |

  - Sin primario no hay D1 espurio. Con todo lo que el modelo ve, la regla decide en ≤ 2 ciclos (≤ 8.6 ms) en la mediana.
  - **Límite que la regla no puede arreglar:** con `modelos_v3`, un NTSC de −6 a −8 dB **en A** se lee libre en 93-99.7 % de las VS1. Es la Pd del modelo sobre el canal activo, no la regla. Pasa al pedido a IA (§12.3). El ensamble lo ve, con fracción libre ≤ 0.02.

**Evidencia de (d) (v14, R14-1 y R14-4)** [V `ESQ/ia15/pa15.py`, VS1 de 4.17 ms con el LO en el centro de A, los dos ONNX del repo en solo lectura (`~/envs/IA`), generadores y modelos de ruido de fase de `verif14/ia/g14v.py`: Wiener 0.5° y 2° con −140 dBc/Hz, y los tres perfiles de PLL del verificador (`pll`, meseta −100 dBc/Hz hasta 150 kHz, 0.23° rms; `plld`, 0.14°; `plld2`, −109 dBc/Hz, ~0.19°, dos LO no correlados). Logs en `ESQ/ia15/logs/`: `fuga_*.txt`, `prim.txt` y `mix_*.txt`]:

- **Sin primario, con la fuga residual que deje el silencio** (150 VS1 por punto). Fracción de VS1 con A no libre, `modelos_v3` / ensamble:

  | Fuga residual en DC | Wiener 0.5° y 2° | `plld` y `plld2` | `pll` (el más pesimista de los simulados) |
  |---|---|---|---|
  | 5, 10, 15, 20 dB | 0 / 0 | 0 / 0 | 0 / 0 |
  | 25 dB | 0 / 0 | 0 / 0 | 0 / **0.47** |
  | 30 dB | 0 / 0 | 0 / 0 | 0.08 / **0.39** |

  Con ≤ 20 dB: 0 de 3000 VS1 por ONNX (4 niveles × 5 modelos × 150; cota 95 % 1.0·10⁻³ por VS1). El perfil `pll` es el más pesimista de los simulados, no un peor caso garantizado: por eso MT-09 exige 10 dB de margen bajo la guarda (§14).
- **Un primario débil con fuga residual** (100 VS1 por punto, `pll` y `plld2`). Fracción no libre, `modelos_v3` / ensamble:

  | Primario en A | Sin fuga | 10 dB | 20 dB | 30 dB | 45 dB |
  |---|---|---|---|---|---|
  | ISDB-Tb −8 dB | 1.00 / 0.99 | 1.00 / 0.99 | 0.98-1.00 / 0.99 | 0.99-1.00 / 0.94-1.00 | 1.00 / 1.00 |
  | ISDB-Tb −6, −4 dB | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 0.99-1.00 | 1.00 / 0.99-1.00 |
  | NTSC −8 dB | 0.00 / 1.00 | 0.00-0.02 / 1.00 | 0.03-0.29 / 1.00 | 0.67-1.00 / 1.00 | 1.00 / **0.05**-1.00 |
  | NTSC −6 dB | 0.61 / 1.00 | 0.56-0.63 / 1.00 | 0.66-0.98 / 1.00 | 1.00 / 1.00 | 1.00 / 0.96-1.00 |
  | NTSC −4 dB | 0.97 / 1.00 | 0.98-0.99 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |

  - Hasta 20 dB la fuga no baja la detección de ningún primario, con ninguno de los dos modelos (la diferencia de 0.98 contra 1.00 es de 2 VS1 en 100).
  - A 45 dB el ensamble pierde un NTSC de −8 dB (1.00 → 0.05 con `plld2`), y la p_A media del ensamble cae de 0.95 a 0.18-0.56 en varios casos. La CNN no es monótona frente a un tono fuerte en DC.
  - Por eso la guarda está en 20 dB, y por eso la opción S saca la fuga del aire en lugar de corregirla.
  - El NTSC débil con `modelos_v3` es la limitación de Pd ya conocida (pedido a IA, §12.3), no un efecto de la fuga.
- **Primario fuerte en A, sin fuga** (60 VS1 por punto): ISDB-Tb y NTSC de +30, +55, +62, +65 y +70 dB dan 60/60 no libres y 60/60 de emergencia con los dos ONNX (D1 en la misma VS1). L_DC del ISDB-Tb: 13.7 / 38.5 / 45.7 / 48.9 / 53.7 dB (SNR − 16.3 dB, igual que el verificador); del NTSC: 2.2 / 27.2 / 34.2 / 37.1 / 42.1 dB. Desde +55 dB los dos pasan la guarda, que también da "no libre". **Es el caso del bloqueante B1: ahora A se juzga siempre, y sale no libre por las dos vías.**
- **Primario débil sin fuga** (la Pd de A con S, sin máscara): ISDB-Tb −8 / −6 / −4 / 0 dB, 0.97-0.98 / 1 / 1 / 1 no libre. Es la Pd sin el hueco de ±0.5 MHz de la v13, que la corría unos 2 dB.
- **Corrección de la v13.** La v13 decía "sin primario, 0 D1 en 10 s en todo el rango" y que los umbrales salían "del modelo de fuga más pesimista que se simuló (Wiener 2°)". Las dos frases eran falsas: con el perfil de PLL `plld2`, la máscara de ±0.5 MHz da A no libre en el 69-100 % de las VS1 a 43-44.9 dB sin primario, con D1 en el 69-100 % de las corridas de 10 s, y Wiener 2° no era el más pesimista (verificador, `verif14/logs/d1sim.txt` y `pa14v_nada.txt`). Las dos frases se retiran junto con R13-1.

**Evidencia de (a) generalizada** [V `ESQ/ia13/ia13.py <escenario> 60` (copia de `verif12/ia/ia_v12.py` con la máscara de todas las posiciones y la exclusión), con los dos ONNX del repo en solo lectura, `~/envs/IA`, los generadores de `verif12/det/g12.py` y el umbral de libre del repo, 0.20. Logs en `ESQ/ia13/logs/`]. Se cuentan capturas que declaran libre a X sobre 60:

Formato: `modelos_v3` / `modelos_v3b_ens`, "crudo → con R12-1 y (b)". "Excluido" = X tiene un bin tapado en su ventana y no se libera (cuenta 0 por regla); entre paréntesis, lo que daría la máscara sin la exclusión.

| Escenario (A = activo; posiciones tapadas respecto del LO) | X con ISDB-Tb −8 dB | X con ISDB-Tb −6 dB | X con NTSC −8 dB | X sin primario: sigue libre |
|---|---|---|---|---|
| Re-sintonizada en X, k = 2, alias de 60 dB (−6.43 MHz) | 1 / 5 → **0 / 0** | 0 / 0 → 0 / 0 | 60 / 30 → **0 / 0** | 0 / 0 |
| Ídem, alias de 70 dB | 56 / 60 → **0 / 0** | 32 / 53 → **0 / 0** | 58 / 60 → **0 / 0** | 0 / 0 |
| Ídem, alias de 70 dB + UL de 25 dB | 18 / 60 → **0 / 0** | 0 / 48 → 0 / 0 | 57 / 60 → **0 / 0** | 0 / 0 |
| k = 4, alias de 60 dB (+5.57 MHz): **excluido** | 2 / 5 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 3 → 0 / 0 (sin exclusión: 9 / 0) | excluido |
| k = 4, alias de 70 dB: excluido | 33 / 60 → 0 / 0 | 4 / 51 → 0 / 0 | 59 / 60 → 0 / 0 | excluido |
| k = 5, alias de 60 dB (−6.86 MHz) | 1 / 4 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 11 → 10 / 0 | 0 / 0 |
| k = 5, alias de 70 dB | 55 / 60 → **0 / 0** | 27 / 54 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 0 |
| k = 8, alias de 60 dB (−7.30 MHz) | 2 / 3 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 7 → 13 / 0 | 0 / 6 |
| k = 8, alias de 70 dB | 57 / 60 → **0 / 0** | 19 / 51 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 0 |
| k = 11, alias de 70 dB (−7.73 MHz) | 54 / 60 → **0 / 0** | 12 / 53 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 1 |
| VS2 con A a +21 MHz, alias de 60 dB (+2.57 MHz; X a −3): **excluido** | 20 / 29 → 0 / 0 | 0 / 0 → 0 / 0 | 47 / 9 → 0 / 0 (sin exclusión: 3 / 0) | excluido |
| Ídem, alias de 70 dB: excluido | 11 / 39 → 0 / 0 | 5 / 20 → 0 / 0 | 18 / 28 → 0 / 0 | excluido |
| Ídem, alias de 70 dB + UL de 25 dB: excluido | 24 / 42 → 0 / 0 | 7 / 27 → 0 / 0 | 29 / 5 → 0 / 0 | excluido |
| VS2 con A parcial en +9 MHz (fracción 0.43; tapa +9.0 y la parte plegada en −9.43), fuga de 60 dB | 11 / 26 → **0 / 0** | 0 / 2 → 0 / 0 | 45 / 7 → **0 / 0** | 3 / 2 |
| Ídem, fuga de 70 dB + UL de 25 dB | 29 / 44 → **0 / 0** | 6 / 20 → 0 / 0 | 32 / 6 → **0 / 0** | 0 / 0 |
| VS1, UL de 25 dB en A | 8 / 58 → **0 / 0** | 0 / 6 → 0 / 0 | 12 / 1 → 0 / 0 | 0 / 0 (A no libre) |
| VS1, ISDB-Tb de 30 dB en A + UL de 25 dB (el detector no marca) | 33 / 60 → **0 / 0** | 1 / 13 → 0 / 0 | 37 / 0 → 0 / 0 | 0 / 0 (A no libre) |
| VS2, fuga de 60 dB + UL de 25 dB en A (+3) | 32 / 9 → 0 / 0 | 2 / 0 → 0 / 0 | 56 / 1 → 0 / 0 | 0 / 0 (marcada) |
| VS2, fuga de 70 dB en A | 10 / 42 → 0 / 0 | 1 / 12 → 0 / 0 | 19 / 33 → 0 / 0 | 0 / 0 |
| **Referencias sin emisión propia fuerte:** VS1 | 1 / 1 → 0 / 1 | 0 / 0 | 8 / 34 → 6 / 33 | 60 / 60 |
| VS2 | 8 / 20 → 3 / 3 | 0 / 0 | 45 / 17 → 55 / 18 | 60 / 60 |
| Re-sintonizada, k = 2, alias de 30 dB | 0 / 0 | 0 / 0 | 54 / 1 → 60 / 1 | 60 / 60 |

- **Con R12-1 y (b), un X con ISDB-Tb de −8 o −6 dB sale libre en 0/60 en todos los escenarios con emisión propia**, con los dos modelos. Con la regla de la v11 (solo A directo) los casos de alias daban lo mismo que el crudo: 56/60 y 60/60 con k = 2 y 70 dB, 55/60 y 60/60 con k = 5, 54/60 y 60/60 con k = 11.
- **NTSC de −8 dB:** con emisión propia, 0-13/60 con `modelos_v3` y 0/60 con el ensamble. Es menos que la referencia sin emisión del mismo modelo (6-60/60 según la geometría): el límite es la Pd de `modelos_v3` con NTSC débil, no la regla (pedido a IA, §12.3).
- **La exclusión hace falta:** con k = 4 y con A a +21 MHz, tapar sin excluir deja a X libre con NTSC −8 dB en 9/60 y 3/60 (`modelos_v3`), porque la zona tapada se come el borde de su ventana.
- **Costo:** con un alias de 60-70 dB tapado a 6.4-7.7 MHz de X, X sin primario sigue libre solo en 0-6/60 (el derrame fuera de ±3.2 MHz lo hace ver ocupado). Esos canales esperan a MT-09, a la captura con el TX deshabilitado o a un salto. A los 30 dB del escenario de referencia no hay costo (60/60).

**Detector (sobre la captura de RX2 a 18.432 MSPS).** Usa la periodicidad del OFDM propio: el CP (128 muestras) repite el final del símbolo 512 muestras después, con período de símbolo de 640 muestras a 6.144 MSPS. El piso, un primario ISDB-Tb (CP de 1024 sobre FFT de 8192 a 8.127 MSPS, en todos los modos y GI), un NTSC, un LTE, una TV adyacente o la fuga no tienen esa estructura.

1. z(t) = captura·e^{−j2πΔt}, con Δ = f_activo − f_LO_RX.
2. FIR paso bajo de 301 coeficientes con corte en 2.9 MHz (`firwin(301, 2.9e6, fs=18.432e6)`) y diezmado ×3, a 6.144 MSPS: y[n].
3. **(v11) Se resta la media móvil de NDC = 16 muestras** (2.6 µs). Saca la fuga del TX, que con el corrimiento por Δ cae en DC.
4. p[n] = y[n]·y*[n+512].
5. **(v11) e[n] = (|y[n]|² + |y[n+512]|²)/2.**
6. Se pliegan p y e con período 640: P[m] = Σ_k p[m + 640k] y E[m] = Σ_k e[m + 640k]. Se suman 128 muestras circulares: S[m] = Σ_{i=0..127} P[(m+i) mod 640] y Es[m] igual con E.
7. **M = max_m |S[m] − media(S)| / media(Es)**. La captura queda **marcada si M > ETA = 0.30**.

No usa piso calibrado ni bloques, y no depende de la potencia absoluta.

**(v12, R12-4; reemplaza la colocación de la v11) Colocación de la captura respecto del TX propio y del UL remoto.**

- **(v14)** En la VS1, además, la captura empieza después del T_off del Cliente y termina antes del T_on más largo (presupuestos en (d)). El centrado de abajo vale para lo que sobra del silencio.
- **Márgenes:** la captura empieza **≥ 100 µs después** del último símbolo propio y del último UL esperado, y termina **≥ 100 µs antes** del siguiente, medido en timestamps de RX y TX. Cuando el silencio sobra, la captura se centra: VS1 FD, (5.418 − 4.17)/2 = **624 µs** por lado; VS1 HD, 4.377 ms de silencio, **103.3 µs** por lado; VS2 con d = 2, 3 capturas de 1 ms con T_retune de 1 ms en 8.68 ms.
- **Presupuesto de error** contra el que se dimensionan los 100 µs: los timestamps de TX y RX salen del mismo reloj del AD9361 y se cuentan en muestras (54 ns a 18.432 MSPS); la latencia del camino TX es fija y se calibra en MT-09; la llegada del UL remoto se corre por la propagación (≤ 13.3 µs a 4 km, ~0 en el banco) y por el error de sincronismo del Cliente, que tiene que quedar dentro del CP (≤ 20.8 µs) para que el UL decodifique. **Peor error ≈ 35 µs**, contra 100 µs de margen. La holgura de la VS1 HD (7 µs de silencio sin usar con 100 µs de cada lado) no es error de colocación: son muestras exactas.
- **El DL propio siempre marca (regla (c)).** Con el detector solo, un DL propio de 50 dB que entra hasta 108 µs en la captura no marca (0/200), y A se lee ≥ 0.65 en 60/60: una evacuación espuria (verificador, escenarios `vs1_dl1000` y `vs1_dl2000`). La regla (c) lo marca por timestamps antes de la CNN, así que esa VS1 va a la extensión de R8-4 en lugar de a D1. Para que un DL propio entre sin marca haría falta un error de la latencia del camino TX > 100 µs, que MT-09 descarta. Se retira la frase de la v11 sobre "un error de colocación de hasta ~200 µs".

**Validez en Δ (R10-2, sin cambios).** A 18.432 MSPS, correr la captura por Δ o por Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz da las mismas muestras. El detector aplica a todo Δ, y no existe la categoría "sin verificación de UL".

**Desempeño (v12, cifras del verificador)** [`verif12/det/logs/pfa.txt`, `ady_2000.txt`, `pd.txt`, `uldl.txt`; mis corridas de la v11 en `ESQ/det12/logs/`]:

- **Falsas alarmas, como tasa** (cota superior Clopper-Pearson al 95 %, una cola):

  | Geometría y entorno | Marcadas / capturas | Tasa | Cota 95 % |
  |---|---|---|---|
  | VS1, toda la grilla (incluida TV adyacente) | 0 / 17 600 | 0 | 1.7·10⁻⁴ |
  | VS2 sin TV adyacente | 0 / 70 000 | 0 | 4.3·10⁻⁵ |
  | VS2 con TV adyacente de 30-60 dB con multitrayecto (Δ = ±3, −15, +21) | 5 / 18 000 (3/12 000 en `ady_2000.txt`) | 2.8·10⁻⁴ | 5.8·10⁻⁴ |
  | Total | 5 / 105 600 | 4.7·10⁻⁵ | 1.0·10⁻⁴ |

  Una falsa alarma cuesta eficiencia, no seguridad: en la VS2 se pierde esa VS2, y en la VS1 se pasa a la extensión de R8-4. La señal del grillado: ISDB-Tb (modo 3 con los cuatro GI de −8 a +50 dB, modos 1 y 2 a 30 dB, en todos los canales de la captura); NTSC de −8 a +60 dB; LTE de 5 y 10 MHz; TV adyacente de 30 a 60 dB; piso +1 a +3 dB; fuga de 45 a 70 dB (0.5°) y de 60 dB (2°); imagen IQ.
- **Detección:**

  | UL en A | VS1 | VS2 |
  |---|---|---|
  | 25, 10, 5 dB | 200/200 | 200/200 |
  | 0 dB | 200/200 | **180-187/200** (la v11 decía 200/200) |
  | −3 dB | 0/200 | 0/200 (0-2/200 en mis corridas) |
  | 25 dB + TV adyacente de 60 dB | 187-200/200 | 187-200/200 |
  | 25 dB + fuga de 60 dB | 200/200 | 200/200 |
  | 25 dB + fuga de 70 dB | 175/200 | **0/200** |
  | 10 dB + fuga de 60 o 70 dB | 0/200 | 0/200 |
  | 25 dB + ISDB-Tb o NTSC de 30 dB en A | 0/200 | 0/200 |
  | Otro par TVWS con la misma numerología en A, 0 y 10 dB | 199-200/200 (bloqueo: conservador) | 199-200/200 |

  Las fallas (fuga de 70 dB, primario en A, UL ≤ 0 dB) quedan cubiertas por (a) y (b), no por la Pd. Un UL no detectado en una VS1 hace que A se lea no libre: cuesta una confirmación o una evacuación espuria (R12-3).
- **(v11) Riesgo a medir:** en 4a-4 RX2 queda en la antena de sensado (`brief_pruebas_banco_cableado_fullduplex.md`) y el UL que le llega por acoplamiento no está medido. Puede estar cerca de 0 dB, donde la Pd en VS2 es 90-94 %. MT-12 mide el nivel del UL remoto en RX2 del Gateway en 4a-4 (§14). Como (a) y (b) no dependen de la Pd, el riesgo es de eficiencia.
- [S] El filtro analógico del AD9361 no está modelado. MT-09 mide la banda útil y el alias (§14).

**Qué hace el Gateway con una captura marcada:** en la VS1 FD, R8-4 (extensión y, si sigue, HD), y la captura entra a la CNN bloqueada por (b); A no se juzga con ella. En la VS1 HD después de una extensión sin éxito, D1 (R12-2). En la VS2, entra bloqueada por (b) y no se reintenta en esa VS2.

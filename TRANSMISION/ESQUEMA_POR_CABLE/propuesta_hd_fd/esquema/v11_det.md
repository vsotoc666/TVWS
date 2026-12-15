**(v10, R10-1 y R10-2; reglas de uso reemplazadas en la v11 por R11-1) Detector de contaminación por UL en las capturas de sensado.** El detector de energía de la v9 confundía un primario con contaminación (`verif10/det/det10_resumen.txt`). La v10 lo cambió por el detector por CP, y la v11 corrige cómo se usa la marca.

**(v11, R11-1) Regla de uso: máscara del activo y bloqueo.** La v10 se apoyaba en que "un UL no detectado solo agrega potencia y empuja hacia 'ocupado'". **Esa premisa es falsa y se retira**, junto con la frase "la Pd no es un requisito de seguridad". La CNN no es monótona entre canales: con contenido fuerte en el canal activo A, un vecino X con un primario débil se lee libre. Ejemplos del verificador (`verif11/ia/logs/e_*.txt`): VS1 con ISDB-Tb de −8 dB en X, 32/60 libres con `modelos_v3`; con un primario de 30 dB en A más un UL de 25 dB, el detector pierde el UL en 60/60 y X sale libre en 50/60, contra 0/60 sin UL. Las dos reglas:

- **(a) Máscara de A.** Para decidir o confirmar cualquier canal X ≠ A, en toda captura en la que A sea visible, los bins de A en **f_A ± 3.2 MHz** se fijan a **0 dB sobre el piso** antes de la CNN. El resguardo de 3.2 MHz es la ventana de decisión de A (±2.8 MHz, `MEDIA_VENTANA_CANAL_MHZ`) más las dos guardas de 0.2 MHz: es lo máximo que se puede tapar sin tocar la ventana de un vecino. A se evalúa **sin máscara y solo en la VS1** (R8-6).
- **(b) Bloqueo.** Una captura en la que A se lee ocupado (solo en la VS1, donde A se evalúa) o que el detector marca **no libera ni confirma ningún canal**. Sí puede marcar canales ocupados. Si A se lee ocupado en la VS1, sigue la evacuación normal (D1, Formato A). El destino del salto sale de Top 4, confirmado antes, no de esa captura.
- Ninguna captura se descarta: toda captura pasa por la CNN.
- **Por qué es seguro ahora.** (a) saca de la entrada todo lo que hay en la banda de A: UL, fuga propia o remota, o un primario en A. (b) cubre lo que (a) no saca: el derrame fuera de ±3.2 MHz cuando A está fuerte. En la VS1, un UL o un primario fuerte en A hacen que A se lea ocupado, y la captura queda bloqueada aunque el detector no vea el UL. En la VS2, A no se evalúa y (a) es la que protege. La seguridad ya no depende de la Pd del detector. La Pd cuesta eficiencia: una VS1 con un UL no detectado lee A ocupado y dispara una evacuación espuria.

**Evidencia de (a) y (b)** [V `ESQ/ia12.py <modelo> 60 <escenario>`, con los ONNX del repo en solo lectura (`IA/modelos_v3/` y `IA/modelos_v3b_ens/`, `~/envs/IA`), los generadores y el detector de `verif11/det/det11.py` y el umbral de libre del repo, 0.20. Logs en `ESQ/logs11/ia_*.txt`]. Se muestra cuántas capturas declaran libre a X (canal vecino, con un ISDB-Tb de −8 dB) sobre 60. Si X no tiene primario, se muestra cuántas veces sigue libre (disponibilidad):

| Escenario (A = activo) | Modelo | Crudo | (a) ±3.0 MHz | **(a) ±3.2 MHz** | (b) sola | **(a) ±3.2 + (b)** | Sin nada en A (referencia) | X sin primario: libre con (a) ±3.2 |
|---|---|---|---|---|---|---|---|---|
| VS1, UL 25 dB en A | v3 / ens | 38 / 60 | 0 / 1 | **0 / 0** | 0 / 0 | **0 / 0** | 1 / 3 | 60 / 60 (con (b): 0, A ocupado) |
| VS1, primario de 10 dB en A + UL 25 dB | v3 / ens | 36 / 60 | 0 / 1 | 0 / 0 | 0 / 0 | **0 / 0** | 1 / 3 | 60 / 60 (con (b): 0) |
| VS1, primario de 30 dB en A + UL 25 dB (evacuación; el detector no marca) | v3 / ens | 46 / 60 | 0 / **12** | 0 / 1 | 0 / 0 | **0 / 0** | 1 / 3 | 60 / 60 (con (b): 0) |
| VS2, fuga propia de 60 dB en A | v3 / ens | 12 / 24 | 1 / 3 | **0 / 1** | 12 / 24 | **0 / 1** | 2 / 5 | 60 / 60 |
| VS2, fuga propia de 70 dB en A | v3 / ens | 17 / 23 | 0 / 0 | 0 / 0 | 17 / 23 | **0 / 0** | 2 / 5 | **35 / 32** |
| VS2, fuga de 60 dB + UL 25 dB en A (el detector no marca) | v3 / ens | 38 / 20 | 1 / 3 | 0 / 0 | 38 / 20 | **0 / 0** | 2 / 5 | 60 / 60 |

- Con (a) ±3.2 MHz y (b), los libres equivocados quedan en **0-1/60**, por debajo de la referencia sin nada en A (1-5/60). Esa referencia es la Pd propia del modelo a −8 dB, que no es tema de este documento. Con ±3.0 MHz el ensamble todavía da 12/60 en el caso de evacuación sin (b): por eso 3.2 MHz y las dos reglas juntas.
- Con ISDB-Tb de −6 y −4 dB en X: 0/60 con (a) ±3.2 en todos los escenarios. El ensamble se evaluó con el umbral 0.20 del repo, no con los umbrales del candidato (VS1 0.0412), que no está promovido.
- **Costo de (a):** con una fuga propia de 70 dB en la VS2, un X libre sigue libre en 32-35/60 (60/60 sin máscara). La máscara no saca todo el derrame de una fuga tan fuerte, y X se lee ocupado de más. Es eficiencia. MT-12 mide el nivel real de la fuga.
- **Costo de (b):** una VS1 con A ocupado no confirma vecinos. Los vecinos se confirman en las VS1 con A libre o en capturas re-sintonizadas.

**Detector (sobre la captura de RX2 a 18.432 MSPS).** Usa la periodicidad del OFDM propio: el CP (128 muestras) repite el final del símbolo 512 muestras después, con período de símbolo de 640 muestras a 6.144 MSPS. El piso, un primario ISDB-Tb (CP de 1024 sobre FFT de 8192 a 8.127 MSPS, en todos los modos y GI), un NTSC, un LTE, una TV adyacente o la fuga no tienen esa estructura.

1. z(t) = captura·e^{−j2πΔt}, con Δ = f_activo − f_LO_RX.
2. FIR paso bajo de 301 coeficientes con corte en 2.9 MHz (`firwin(301, 2.9e6, fs=18.432e6)`) y diezmado ×3, a 6.144 MSPS: y[n].
3. **(v11) Se resta la media móvil de NDC = 16 muestras** (2.6 µs); la v10 usaba 128. Saca la fuga del TX, que con el corrimiento por Δ cae en DC. Con 128 muestras, el ruido de fase de una fuga de 60 dB quedaba en y y tapaba el UL: con fuga de 60 dB y UL de 25 dB, M = 0.05-0.16 en la VS2 (0/60 marcadas). Con 16 da 0.40-0.53 (200/200).
4. p[n] = y[n]·y*[n+512].
5. **(v11) e[n] = (|y[n]|² + |y[n+512]|²)/2** (versión simétrica; la v10 no la escribía y usaba |y[n]|²).
6. Se pliegan p y e con período 640: P[m] = Σ_k p[m + 640k] y E[m] = Σ_k e[m + 640k]. Se suman 128 muestras circulares: S[m] = Σ_{i=0..127} P[(m+i) mod 640] y Es[m] igual con E.
7. **M = max_m |S[m] − media(S)| / media(Es)**. La captura queda **marcada si M > ETA = 0.30**.

No usa piso calibrado ni bloques, y no depende de la potencia absoluta.

**(v11) Colocación de la captura respecto del TX propio.** La captura de sensado empieza **≥ 100 µs después del último símbolo propio** y termina **≥ 100 µs antes del primer símbolo propio siguiente**, medido sobre los timestamps de RX y TX. Además, el detector con e simétrica tolera un DL propio de 50 dB que entra hasta 108 µs (2000 muestras) en el final de la captura: 0/200 en VS1 y VS2 (M máx 0.25). Con 217 µs (4000 muestras) marca 200/200. Con |y|² sola, la v10 marcaba 36-99/100 con 33-54 µs (verificador). Los dos márgenes juntos cubren un error de colocación de hasta ~200 µs. Los silencios comunes alcanzan con los márgenes: VS1 FD, 4.17 + 0.2 ≤ 5.418 ms; VS2 d = 2, 3 capturas de 1 ms con T_retune 1 ms en 8.68 ms.

**Validez en Δ (R10-2, sin cambios).** A 18.432 MSPS, correr la captura por Δ o por Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz da las mismas muestras. El detector aplica a todo Δ, y no existe la categoría "sin verificación de UL".

**Desempeño (v11)** [V `ESQ/det12/det12.py` (copia de `verif11/det/det11.py` con NDC = 16, e simétrica y el escenario `ul+fuga`), la grilla del verificador `verif11/det/jobs.txt` más 36 casos de UL con fuga y 50 de DL propio; logs `ESQ/det12/logs/todo.txt` y `ul_bajo.txt`]:

- **Falsas alarmas: 0 en 75 600 capturas sin UL** (M máx 0.162). Geometrías: VS1 (Δ = 0) y VS2 con Δ = ±3, +9, −15 y +21 MHz. Señales:
  - ISDB-Tb real: modo 3 con los cuatro GI de −8 a +50 dB, modos 1 y 2 a 30 dB, y en todos los canales de la captura;
  - NTSC real de −8 a +60 dB;
  - LTE de 5 y 10 MHz a 10 y 30 dB;
  - TV adyacente de 30 a 60 dB;
  - piso +1, +2 y +3 dB;
  - fuga de 45 a 70 dB con ruido de fase de 0.5°, y de 60 dB con 2°;
  - imagen IQ.
- **Detección:**

  | UL en A | VS1 y VS2 (Δ = 0, ±3, +9, −15, +21; con fuga también −6, +12 y +18) |
  |---|---|
  | 25, 10, 5 dB | **200/200** en todas (v10: 124-197/200 a 5 dB) |
  | 0 dB | 200/200 (Δ = 0, +3, −6) |
  | −3 dB | 0-2/200 |
  | 25 dB + TV adyacente de 60 dB | 187-200/200 |
  | 25 dB + fuga de 60 dB | 200/200 |
  | 25 dB + fuga de 70 dB | 175/200 en VS1, **0/200** en VS2 |
  | 10 dB + fuga de 60 o 70 dB | 0/200 |
  | 25 dB + ISDB-Tb o NTSC de 30 dB en A | 0/200 |
  | Otro par TVWS con la misma numerología en A, 0 y 10 dB | 199-200/200 ("solo ocupado": conservador) |

  Las fallas (fuga de 70 dB, primario en A) quedan cubiertas por (a) y (b), no por la Pd.
- **(v11) Riesgo a medir (corrige la v10):** la v10 decía que el UL contaminante llega "con ~39 dB en el banco". En 4a-4 RX2 queda en la antena de sensado (`brief_pruebas_banco_cableado_fullduplex.md`), y el UL que le llega por acoplamiento no está medido. Puede estar cerca de 0 dB, donde la Pd del detector de la v10 era 10 % / 0 % (verificador). Con el de la v11 es 200/200 a 0 dB y 0-2/200 a −3 dB. MT-12 mide el nivel del UL remoto en RX2 del Gateway en 4a-4 (§14). Como (a) y (b) no dependen de la Pd, el riesgo es de eficiencia: VS1 contaminadas no detectadas y evacuaciones espurias.
- [S] El filtro analógico del AD9361 no está modelado. MT-09 mide la banda útil y el alias (§14).

**Qué hace el Gateway con una captura marcada:** en la VS1, R8-4 (extensión y, si sigue, HD), y la captura entra a la CNN bloqueada por (b). En la VS2 entra bloqueada por (b) y no se reintenta en esa VS2.

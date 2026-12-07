# PA y LNA — verificación contra la hoja técnica real

Compara lo que el proyecto necesita del PA y del LNA con lo que cumplen los
modelos comprados. Las especificaciones viven en `SPECS EQUIPOS/PA.md` y
`SPECS EQUIPOS/LNA.md`; las cifras de enlace, en `LINK_BUDGET/`. Si se
evalúa un repuesto, se usa el mismo checklist punto por punto, sin asumir
que cumple lo que su hoja técnica no dice.

Las secciones conservan su numeración (§3, §4) porque `LINK_BUDGET/` y
otros docs las citan.

---

## 3. Verificación del PA contra `SPECS EQUIPOS/PA.md`

El componente real es **"PA OEM 2W 1-900MHz"**, mismo modelo en ambos
nodos (Gateway y Cliente).

### 3.1 Checklist punto por punto

| # | Requisito | Valor objetivo del proyecto | Valor real (`SPECS EQUIPOS/PA.md`) | ¿Cumple? |
|---|---|---|---|---|
| 1 | Rango de frecuencia | Cubre 470–698 MHz con margen | **1–900 MHz** | ✅ Cumple con amplio margen |
| 2 | Ganancia | ~27 dB | **30 dB típica a 500 MHz** (máx. 42 dB) | ✅ Cumple, algo más de lo esperado |
| 3 | Potencia de salida | 2 W (+33 dBm) P1dB nominal | **P1dB >32 dBm; +33 dBm es la potencia de salida máxima/Psat, no P1dB** — son cifras distintas en el datasheet real | ⚠ Cumple aproximadamente — el proyecto usaba "P1dB" y "Psat" como sinónimos; no lo son. `LINK_BUDGET/` ya usa 32 dBm (el piso documentado) |
| 4 | Clase de operación | Lineal — Clase AB (ver §3.2) | **Clase A** | ⚠ Excede el requisito (mejor linealidad) a costa de eficiencia — ver §3.2 |
| 5 | Backoff / P1dB | ≥6–9 dB de backoff | 7.5 dB sobre P1dB=32dBm → salida +24.5 dBm | ✅ Cumple, dentro del rango |
| 6 | ACPR o spec de linealidad equivalente | Documentado en hoja técnica | **No documentado** | ❌ Gap real — no hay forma de confirmar spectral regrowth sin medición propia |
| 7 | Entrada máxima tolerada | No se había pedido explícitamente antes | **+3 dBm** — el bladeRF a ganancia máxima entrega ~+5.7 dBm (por encima del límite) | ⚠ Requiere reducir la ganancia TX del bladeRF por software antes de conectar — ver §3.4, riesgo real si se opera mal |
| 8 | Eficiencia | Deseable, más crítico en el Cliente (batería/solar) | No documentada explícitamente; Clase A es la topología menos eficiente (15-35% típico) | ❌ Punto débil para el Cliente — agrava el vacío de alimentación ya señalado en `claudedocs/estructura_fisica_instalacion.md` §6.2 |
| 9 | Conectores | SMA en la entrada (pigtail desde bladeRF); salida hacia el resto de la cadena | **SMA-hembra ambos lados** | ✅ Cumple — y de hecho toda la cadena (antena, LNA) resultó ser SMA, no N como se documentaba antes (ver `claudedocs/estructura_fisica_instalacion.md`) |
| 10 | Alimentación DC | Verificar consumo | **12V DC, 300-400mA** (3.6-4.8W) | ✅ Dato confirmado — usar para dimensionar la batería del Cliente (§6.2 del doc de estructura física) |
| 11 | Térmico | Verificar si necesita disipador/ventilación | **PCB sobre disipador pasivo de aluminio estriado** — sin ventilador | ⚠ Sin ventilación activa; Clase A genera más calor que AB para la misma salida RF — vigilar temperatura en operación continua, sobre todo en el gabinete IP65 del Cliente sin refrigeración |
| 12 | Precio y disponibilidad | Verificar contra presupuesto | Ya comprado, S/165 c/u (`PRESUPUESTO COMPLETO.xlsx` #15) | ✅ Resuelto |
| 13 | Dimensiones físicas | No especificado antes | **55×40×30mm, 56g** | Informativo — cabe holgadamente en el gabinete IP65 (300×250×150mm) |

### 3.2 ¿El hecho de ser Clase A (no AB) es un problema?

**No es un defecto, es sobre-cumplimiento con una contrapartida.** Clase A
da la mejor linealidad posible (favorable para ACPR/spectral regrowth,
aunque no esté medido — punto 6 de la tabla), pero es la topología menos
eficiente (15–35% típico, consumo de reposo constante incluso sin
transmitir). Esto **no cambia el punto de operación de backoff** (7.5 dB
sigue siendo válido, calculado desde P1dB real) pero sí:

- **Agrava el problema de alimentación del Cliente** (`claudedocs/estructura_fisica_instalacion.md`
  §6.2) — un PA Clase A consume más DC por vatio de RF que uno Clase AB,
  y el presupuesto de energía del Cliente ya era un vacío antes de este
  dato.
- **Genera más calor** para la misma salida RF — relevante para el
  disipador pasivo sin ventilador (punto 11 de la tabla).

### 3.3 Gap real: ACPR no documentado

El único requisito que el datasheet real **no cubre** es la métrica más
directamente ligada al riesgo regulatorio (punto 6). El proyecto no tiene
instrumentación de laboratorio RF de precisión para medir esto de
forma independiente. Mientras no se mida:

- Operar dentro del rango de backoff decidido (7.5 dB, `claudedocs/arquitectura_enlace_datos.md` §5) es la única
  mitigación disponible — más backoff reduce distorsión, aunque no hay
  cifra de ACPR confirmada que diga cuánto exactamente.
- Tratar el cumplimiento normativo de PSD (`claudedocs/cumplimiento_normativo_tvws.md`)
  como válido para potencia media, no como garantía de que no hay
  spectral regrowth hacia canales TV adyacentes.

### 3.4 ⚠ Punto de operación del SDR — no conectar el PA a la ganancia máxima del bladeRF

Hallazgo nuevo (28/08/2026, al tener el datasheet real): el bladeRF a su
ganancia TX máxima entrega ~+6 dBm (~+5.7 dBm tras el pigtail) — **por
encima** de la entrada máxima tolerada del PA (+3 dBm). Con la ganancia
típica real del PA (30 dB a 500 MHz), el nivel de entrada necesario para
llegar al punto de operación decidido (+24.5 dBm de salida, backoff 7.5 dB)
es de aproximadamente **-5 a -6 dBm** — muy por debajo tanto del máximo del
bladeRF como del máximo tolerado por el PA. **Antes de conectar el PA**, hay
que bajar la ganancia TX del bladeRF por software (parámetro de
`gr-bladeRF`/`libbladeRF`, no un atenuador físico adicional — aunque el
kit de atenuadores SMA ya comprado, `PRESUPUESTO COMPLETO.xlsx` #2, sirve
como verificación de banco si se quiere confirmar el nivel antes de
conectar el PA real). No hacerlo arriesga sobrecargar la entrada del PA.

---

## 4. Verificación del LNA contra `SPECS EQUIPOS/LNA.md`

El componente real es **Nooelec LaNA**, mismo modelo para las 3 unidades
compradas (Gateway RX1, Cliente RX1, Gateway RX2/sensado).

| # | Requisito | Valor objetivo del proyecto | Valor real (`SPECS EQUIPOS/LNA.md`) | ¿Cumple? |
|---|---|---|---|---|
| 1 | Rango de frecuencia | 400–1000 MHz (cubre 470–698 MHz) | **20 MHz–4000 MHz** | ✅ Cumple con mucho margen |
| 2 | Figura de ruido (NF) | ≤1 dB | **0.8-1.0 dB (0.9 típico) a 1000 MHz** | ✅ Cumple — cifra a 1000 MHz, la más cercana disponible a la banda TVWS (no hay cifra específica a 470-698 MHz) |
| 3 | Ganancia | 15–25 dB | **+20 dB a 1000 MHz (S21)** | ✅ Cumple, dentro del rango |
| 4 | Manejo de señal grande (IIP3 / P1dB) | Alto, no solo mirar NF | **OP1dB 13-20 dBm (18 típico); entrada máxima 0 dBm** | ⚠ Dato de salida a compresión sí está, pero conviene no exceder los 0 dBm de entrada máxima — relevante si un primario de TV muy cercano/fuerte satura el LNA |
| 5 | Conectores | Compatibles con el resto de la cadena | **SMA-hembra ambos lados (RF Input, RF Output)** | ✅ Cumple — coincide con el PA y la antena, toda la cadena es SMA |
| 6 | Alimentación DC | Verificar consumo, especialmente Cliente | **3.3-5.5V (5V típico), 70-100mA (85 típico) — USB, bias-tee o pines** | ✅ Bajo consumo (~0.4-0.5W); bias-tee es alimentado por el propio bladeRF (circuito integrado en sus puertos RF, sin inyector externo — ver `claudedocs/estructura_fisica_instalacion.md` §6.1) |
| 7 | Montaje | Cerca de la antena, antes del tramo largo de cable | Dimensiones 80×30×20mm, 52g — módulo pequeño, encapsulado | ✅ Apto para montaje en el tope del mástil, ver plano en `claudedocs/estructura_fisica_instalacion.md` §3.2 |
| 8 | Precio y disponibilidad | Verificar presupuesto | Ya comprado (`PRESUPUESTO COMPLETO.xlsx` #4 y "Gastos de subvención" #4) | ✅ Resuelto |

**Conclusión LNA:** el componente real cumple todos los requisitos del
proyecto sin reservas — es el componente mejor verificado de los dos
(a diferencia del PA, que tiene el gap de ACPR).

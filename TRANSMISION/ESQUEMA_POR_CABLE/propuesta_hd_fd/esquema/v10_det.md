**(v10, R10-1 y R10-2) Detector de contaminación por UL en las capturas de sensado (reemplaza R9-5).** El verificador mostró que la rama de energía de la v9 confunde un primario con contaminación: un ISDB-Tb a −3 dB en el canal activo da 95/100, y un NTSC a 0 dB, una TV adyacente de ≥ 40 dB o un piso 2 dB más alto dan 100 % (`verif10/det/det10_resumen.txt`). Con la regla de la v9 eso descartaba justo las capturas que ven un primario.

**Regla de uso (R10-1).**

- **Ninguna captura se descarta por sospecha.** Toda captura (VS1, VS2, re-sintonizada) va a la CNN.
- Si el detector la marca, la captura **solo puede aportar "ocupado"** para cualquier canal: no libera ni confirma un `pendiente_vs1`. Si la CNN dice "ocupado" en el canal activo, sigue la evacuación normal (D1, Formato A).
- El razonamiento es la asimetría del umbral. Un UL no detectado solo agrega potencia, y eso empuja la CNN hacia "ocupado" (evacuación espuria, conservadora), nunca hacia "libre". Por eso la Pd no es un requisito de seguridad y la Pfa solo cuesta eficiencia. Lo que sí es de seguridad es que la marca no descarte primarios, y eso lo da esta regla aunque el detector falle.
- La extensión de la VS1 y la vuelta a HD de R8-4 se disparan **solo** con este detector.

**Detector (sobre la captura de RX2 a 18.432 MSPS).** Usa la periodicidad del OFDM propio: el CP (128 muestras) repite el final del símbolo 512 muestras después, con período de símbolo de 640 muestras a 6.144 MSPS. Ni el piso ni un primario ISDB-Tb (CP de 1024 sobre FFT de 8192 a 8.127 MSPS), un NTSC, una TV adyacente o la fuga tienen esa estructura.

1. z(t) = captura·e^{−j2πΔt}, con Δ = f_activo − f_LO_RX.
2. FIR paso bajo de 301 coeficientes con corte en 2.9 MHz (`firwin(301, 2.9e6, fs=18.432e6)`) y diezmado ×3, a 6.144 MSPS.
3. Se resta la media móvil de 128 muestras, que saca la fuga DC (es el tono del TX propio en la VS1, o el resto de la fuga en las otras geometrías).
4. p[n] = y[n]·y*[n+512].
5. Se pliega p con período 640: P[m] = Σ_k p[m + 640k]. También se pliega |y|² igual: E[m].
6. Se suman 128 muestras circulares de P y de E: S[m] y Es[m].
7. **M = max_m |S[m] − media(S)| / media(Es)**. La captura queda **marcada si M > ETA = 0.30**.

Sin piso calibrado ni bloques. No depende de la potencia absoluta, así que un piso más alto o un primario fuerte no lo disparan.

**Validez en Δ (R10-2).** A 18.432 MSPS, correr la captura por Δ o por Δ_a = ((Δ + 9.216) mod 18.432) − 9.216 MHz da **las mismas muestras**. Si el UL entra en la captura, directo o por alias, el detector lo ve donde cae. Si el filtro del AD9361 lo saca, la captura no está contaminada. Por eso:

- El detector aplica a **todo Δ**, también \|Δ\| ≥ 12 MHz.
- **Se retira la categoría "sin verificación de UL" de la v9.** Con ella, una VS2 a 2 o más canales del activo nunca podía liberar, y Top 4 y Targeted Rendezvous se quedaban sin candidatos (B2). La frase de la v9 "no es una pérdida nueva" era falsa y se retira.
- Con \|Δ_a\| entre ~6.4 y 9.216 MHz, parte del UL cae en la transición del filtro. El detector ve solo la parte que pasa, con menos Pd. Pero lo que no pasa tampoco llega a la CNN, y un UL no detectado solo empuja hacia "ocupado" (arriba).

**Desempeño** [V `ESQ/det10p.py <n> <Δ MHz> <ms> <escenario> [parámetros]`, que importa los generadores del verificador de `verif10/det/det10.py` y agrega `isdb_ofdm` (ISDB-Tb modo 3 real: FFT 8192, CP 1024, 5617 portadoras, remuestreado 567/250). Logs en `ESQ/logs10/det_*.txt` (grilla, 200 capturas por punto, 400 de ruido solo) y `ESQ/logs10/eta30/*.txt` (ETA 0.30, 1000 capturas)]. Primario y UL en el canal activo; SNR en la banda del canal.

| Escenario sin UL (Pfa) | VS1, Δ = 0, 4.17 ms | VS2, Δ = +3, 1 ms | VS2, Δ = −6, 1 ms |
|---|---|---|---|
| Ruido (1000) | 0, M máx 0.044 | 0, 0.106 | 0, 0.103 |
| ISDB-Tb (ruido de banda y OFDM modo 3) −8, −5, −3, 0, 10, 20, 30 dB | 0/2800, máx 0.050 | 0/2800, máx 0.112 | 0/2800, máx 0.112 |
| NTSC −8 … 30 dB | 0/1400, máx 0.045 | 0/1400, máx 0.118 | 0/1400, máx 0.095 |
| TV adyacente 30, 40, 50, 60 dB, a ±6 MHz del activo, hombros −38 dBc | 0/1600, máx 0.048 | 0/1600, máx 0.116 | 0/1600, máx 0.116 |
| Piso +1, +2, +3 dB sin recalibrar | 0/600 | 0/600 | 0/600 |
| Fuga del TX 45/60/70 dB, ruido de fase 0.5° | 0/600, máx 0.044 | 0/600, máx 0.066 | 0/600, máx 0.076 |
| Fuga 60 dB, ruido de fase 2° (1000) | 0, máx 0.124 | 0, máx 0.261 | **1**, máx 0.300 |
| Imagen IQ de un canal a 60 dB | 0/200 | 0/200 | 0/200 |

| Escenario con UL (Pd) | VS1 | VS2 Δ = +3 | VS2 Δ = −6 |
|---|---|---|---|
| UL 25 dB | 200/200, M mín 0.71 | 200/200, 0.54 | 200/200, 0.53 |
| UL 10 dB | 200/200 | 199/200 | 200/200 |
| UL 5 dB | 197/200 | 132/200 | 124/200 |
| UL 25 dB + TV adyacente 60 dB | 155/200 | 130/200 | 188/200 |
| UL 25 dB + ISDB-Tb 30 dB en el mismo canal | 0/200 | 0/200 | 0/200 (M máx 0.251) |

- **Pfa:** 0 en 23 400 capturas de la grilla. El único caso que se acerca es la fuga de 60 dB con 2° de ruido de fase (1/1000 en Δ = −6), que es un estrés: el modelo de la v9 usa 0.13°. Con ETA 0.25, 1/200 en ese mismo caso; por eso 0.30.
- **Pd:** un UL contaminante llega con la SNR del enlace (≥ 25 dB en campo, ~39 dB en el banco), y a 25 dB la Pd es 100 % en las tres geometrías. Con una TV adyacente de 60 dB baja a 65-94 %. Con un primario de 30 dB en el mismo canal, el detector no ve el UL. Las dos fallas caen del lado seguro: la CNN ve el primario y dice "ocupado".
- **Costo de una Pd baja:** una VS1 con un UL no detectado puede leer el canal activo como ocupado y disparar una evacuación espuria. El D1 pide confirmar con otra VS1 por debajo de "emergencia" (`clasificar_estado`). Es eficiencia, no regulación.
- [S] El filtro analógico del AD9361 no está modelado. MT-09 mide la banda útil y el alias (§14).

**Qué hace el Gateway con una captura marcada:** en la VS1, R8-4 (extensión y, si sigue, HD) y la captura va igual a la CNN como "solo ocupado". En la VS2 la captura va a la CNN como "solo ocupado" y no se reintenta en esa VS2. Ya no se descarta.

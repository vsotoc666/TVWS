   - **(v9, R9-1) ω de largo plazo desde la CPE de la SI (reemplaza la pendiente corta de R8-7).** El verificador mostró que la pendiente de la v8 **empeoraba casos que la v7 había validado**: Cliente a SIR_in −10 dB con CFO de la SI 3 Hz, de 40.8 a 22.2 dB; ε 0.25, de 26.7 a 21.2 dB; ε 0.5, de 20.7 a 13.6 dB; el Gateway perdía 6-11 dB (`verif9/logs/debil*`, `eps3_*`). La causa es que ω̂ salía de pares de un solo símbolo dentro de los mismos 20 símbolos. Con el tono fuerte, su ruido de fase es grande frente al tono, y con el ICI del deseado (ε alto) peor (`verif9/misc/dcnet9.py`). Estimador nuevo:
     1. **ω de la CPE de la SI.** Al empezar el hueco se toma la CPE de la SI de las **últimas W_CPE = 20 tramas propias con señal**: un valor por símbolo, estimado con todas las subportadoras de la SI, que ya calcula la SIC.
        - Grueso: la pendiente media dentro de cada trama.
        - Fino: el avance de fase entre tramas propias consecutivas, desenvuelto contra el grueso, por mínimos cuadrados en el tiempo.
        - El CFO de la SI es una propiedad estable de la placa (LO TX y LO RX del mismo AD9361, MT-11), así que 43 ms de historia alcanzan, y la estimación no depende del TNR del bin DC.
        - Se recalcula al inicio de cada hueco.
     2. **Componente estática b.** El ajuste de dos componentes con SI (tono = a·e^{jφ_CPE} + b, §9.3) ya da b, el DC estático del lado RX que no gira. Se resta de cada medida del bin DC **antes** de rotar y se suma después.
     3. ẑ(t_n) = media de (z_m − b)·e^{jω(t_n − t_m)} en los últimos k_dc = 20 símbolos, y tono(t) = ẑ(t_n)·e^{jω(t − t_n)} + b dentro del símbolo.
     4. **Sin CPE previa** (por ejemplo, un hueco que empieza antes de tener 1 trama propia con señal, lo que no pasa después de la secuencia de arranque): ω = arg(Σ z_m·z*_{m−1})/640 sobre **todos** los pares del hueco desde su inicio, no solo los de la ventana (el `dcnet9b.py` del verificador: residuo de −4.8 a −13.5 dB re ruido del bin en todo TNR y CFO).

     Precisión: con CFO de la SI 30 Hz, el ω de la CPE sale en 29.9992 Hz. Rango: el grueso no tiene ambigüedad hasta ±4.8 kHz en CPE por símbolo. En CPE por trama, el fino sin grueso tolera ±230 Hz (una trama propia por cada 13230 muestras; ±115 Hz en la fase HD, una cada 26460).

     Evidencia [V `ESQ/sim_fd6.py` con `dc_est="hib"` (y `"cpe"`, `"larga"` para comparar), `ESQ/hueco9p.py <lado> largo <SIR> dc 15 <Hz> 20 hib 60 <ε>`, logs `ESQ/logs9/hib_<lado>_<SIR>_<ε>_<Hz>.txt`]. Condiciones: hueco propio de 42 tramas (19 a 60), 600 palabras por punto, ADC con fondo de escala fijo, ruido de fase 0.13°. SINR de control medio del hueco; en todos los puntos 600/600 y 0 falsas. Cada celda es el rango sobre CFO de la SI 3 / 30 / 100 Hz:

     | SIR_in | Cliente, ε 0.12 | Cliente, ε 0.25 | Cliente, ε 0.5 | Gateway, ε 0.12 | Gateway, ε 0.25 | Gateway, ε 0.5 |
     |---|---|---|---|---|---|---|
     | −27 dB | 36.2-36.3 | 33.5-33.8 | 25.9-26.0 | 36.6-36.7 | 36.5 | 36.0-36.2 |
     | −24 dB | 38.1 | 34.6-34.8 | 26.0-26.4 | 38.6-38.7 | 38.4 | 37.9-38.0 |
     | −10 dB | 41.1-41.2 | 35.7-36.0 | 25.9-26.2 | 42.2 | 41.6-41.7 | 40.6-40.9 |
     | 0 dB | 41.3-41.4 | 35.7-36.0 | 26.4-26.5 | 42.3-42.4 | 41.8-41.9 | 40.9-41.0 |
     | +10 dB | 41.2-41.4 | 35.8-36.1 | 26.1-26.5 | 42.3-42.4 | 41.8-41.9 | 40.7-40.9 |

     - **Mínimo por trama** en todo el barrido: **25.1 dB** (Cliente, ε 0.5). Con ε ≤ 0.25 el mínimo es **32.9 dB**.
     - **Contra la media simple de la v7** en sus casos validados (CFO de la SI 3 Hz, ε 0.12): el Cliente a −10 / 0 dB da 41.1 / 41.3 dB, contra 40.6 / 41.3 con la media (`ESQ/logs9/ref_media_*`; verificador 40.8 / 41.2). A ε 0.25 da 33.5 contra 26.7. El estimador nuevo nunca queda debajo de la media, porque con ω exacto la media rotada es la media simple sin el error de rotación.
     - **Contra la pendiente de la v8** en los casos del verificador: Cliente −10 dB / 3 Hz, 22.2 → 41.1; ε 0.25, 21.2 → 33.5; ε 0.5, 13.6 → 25.9; −10 dB, ε 0.25, 30 Hz, 13.7 → 35.8. Gateway −10 dB, 31.3 → 42.2.
     - **DC estático del RX de −20 dB** (`ESQ/logs9/dcrx_*`): Cliente 33.5-36.3 dB y Gateway 36.5-36.7 dB (ε 0.12 / 0.25, 3 y 100 Hz). Sin restar b (variante `cpe`), el Cliente cae a 23.8 dB a 30 Hz / ε 0.25. Con la media simple y ese DC, el Cliente a 100 Hz / ε 0.25 da **0/600** (`dcrxmedia_*`). Por eso b se resta.
     - **Combinado** (PN 1°, CFO de la SI 100 Hz, ε 0.25, hueco de 132 tramas; `ESQ/logs9/combo_*`): Cliente 1950/1950, 28.0 dB; Gateway 1950/1950, 29.0 dB (pendiente v8, verificador: 21.4 / 27.6).
     - **Fase HD de arranque** (modelo fiel, tono restado y re-estimado cada ciclo; `ESQ/logs9/hd1200_*`, `hd_*`): con CFO de la SI 3 Hz, **1200/1200** en los cuatro puntos. Gateway −24 / −27: 38.1 / 36.2 dB; Cliente: 34.9 / 33.9 dB. Con 30 Hz y 600 palabras: Gateway 38.0 / 36.3 y Cliente 34.8 / 34.0 dB (v8 con pendiente: Cliente 30.9 / 30.8).
     - Corrección de la v8: la frase "a 3 Hz cuesta ~1 dB en el Cliente frente a la media simple" valía solo a SIR_in −27 dB y ε 0.12. A SIR_in −10 dB la pendiente costaba 18.6 dB, y a ε 0.25 5.5 dB. Se retira junto con el estimador.
     - [S] El estimador supone que la fuga del TX gira con el mismo CFO que la SI. Es así por construcción: las dos atraviesan el LO de TX y el de RX. MT-11 mide ese CFO y MT-09 el DC estático (§14).

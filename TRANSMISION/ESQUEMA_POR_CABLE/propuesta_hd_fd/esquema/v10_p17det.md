13. **(v10, R10-1; reemplaza el criterio 13 de la v9) Detector de contaminación en las capturas de sensado.** Captura de RX2 a 18.432 MSPS sintética, con los generadores de `verif10/det/det10.py` más ISDB-Tb modo 3 real (`ESQ/det10p.py`), en la VS1 (Δ = 0, 4.17 ms) y en VS2 con Δ = +3 y −6 MHz (1 ms). Detector de §9.2 con ETA = 0.30:
    - **Falsas alarmas (requerido):** 0 en ≥ 200 capturas por punto, sin UL, con:
      - ISDB-Tb (ruido de banda y OFDM modo 3) y NTSC en el canal activo a −8, −5, −3, 0, 10, 20 y 30 dB;
      - TV adyacente de 30 a 60 dB en ±6 MHz;
      - piso 1, 2 y 3 dB más alto que el calibrado;
      - fuga del TX propio de 45 a 70 dB con ruido de fase 0.5°;
      - imagen IQ de 60 dB.

      Y ≤ 1 en 1000 con la fuga de 60 dB y ruido de fase 2°. Referencia: 0/23 400 y 1/1000 (§9.2).
    - **Detección (requerido):** ≥ 199/200 con un UL de 25 dB en las tres geometrías (referencia: 200/200). Se reporta sin exigir la Pd a 5 y 10 dB y con TV adyacente o primario en el mismo canal.
    - **Regla de uso (requerido):** una captura marcada pasa por la CNN y solo puede subir la ocupación de un canal: con el canal libre en la captura y la marca puesta, el canal no pasa a libre ni sale de `pendiente_vs1`. Una captura marcada **con un primario** en un canal deja ese canal ocupado (la marca no la descarta).
    - **Δ grande:** con \|Δ\| = 12, 15 y 20 MHz y el UL en el canal activo, la prueba verifica que el detector corrido por Δ da el mismo M que corrido por Δ_a (mismas muestras), y que una captura sin marca se usa normalmente (ya no hay "sin verificación de UL").

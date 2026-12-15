13. **(v10, R10-1; reescrito en la v11, R11-1) Detector de contaminación y reglas de uso.** Captura de RX2 a 18.432 MSPS sintética, con los generadores de `verif11/det/det11.py` y el detector de §9.2 (NDC = 16, e simétrica, ETA = 0.30). Geometrías: VS1 (Δ = 0, 4.17 ms) y VS2 con Δ = ±3, +9, −15 y +21 MHz (1 ms).
    - **Falsas alarmas (requerido):** 0 en ≥ 200 capturas por punto, sin UL, en la grilla de `verif11/det/jobs.txt`:
      - ISDB-Tb (modo 3 con GI 1/4..1/32 de −8 a +50 dB; modos 1 y 2 a 30 dB; ISDB en todos los canales de la captura);
      - NTSC de −8 a +60 dB;
      - LTE de 5 y 10 MHz;
      - TV adyacente de 30 a 60 dB;
      - piso +1 a +3 dB;
      - fuga de 45 a 70 dB (0.5°) y de 60 dB (2°);
      - imagen IQ.

      Referencia: 0/75 600, M máx 0.162.
    - **Detección (requerido):** ≥ 199/200 con un UL de 5, 10 y 25 dB y con un UL de 25 dB más una fuga de 60 dB, en todas las geometrías (referencia: 200/200). Se reporta sin exigir: 0 y −3 dB, UL más TV adyacente, UL más fuga de 70 dB, UL más primario en A.
    - **(v11) DL propio en el borde (requerido):** un DL propio de 50 dB que entra L muestras en el final de la captura (L = 0, 100, 200, 300, 600, 700, 1000, 1300, 1500 y 2000, es decir ≤ 108 µs) da 0 marcas en ≥ 200 capturas por punto, en VS1 y VS2 (referencia: 0/200 en todos, M máx 0.253). Con L = 4000 (217 µs) marca (200/200) y la prueba lo reporta. Además verifica que el planificador coloca la captura con ≥ 100 µs de margen a los símbolos propios de cada lado (§9.2).
    - **(v11) Reglas de uso (a) y (b) (requerido), con los ONNX del repo (`modelos_v3` y `modelos_v3b_ens`) y el umbral de libre del repo:**
      - **Caso pareado "primario en A + UL" con un vecino débil:** VS1, ISDB-Tb de 30 dB en A + UL de 25 dB, ISDB-Tb de −8 dB en X (vecino). Con (a) ±3.2 MHz y (b): **0/60** X libre con los dos modelos (crudo: 46/60 y 60/60).
      - VS1, UL de 25 dB en A con y sin primario de 10 dB en A: 0/60 con (a)+(b).
      - VS2, fuga propia de 60 y 70 dB en A, con y sin UL de 25 dB: X con −8 dB libre en ≤ la referencia sin nada en A (0-1/60, contra 2-5/60), con los dos modelos.
      - Una captura con A ocupado en la VS1, o marcada, no libera ni confirma ningún canal, y sí puede marcarlos ocupados.
      - Referencia: `ESQ/logs11/ia_*.txt` (§9.2).
    - **Δ grande:** con |Δ| = 12, 15 y 20 MHz y el UL en el canal activo, el detector corrido por Δ da el mismo M que corrido por Δ_a (mismas muestras).

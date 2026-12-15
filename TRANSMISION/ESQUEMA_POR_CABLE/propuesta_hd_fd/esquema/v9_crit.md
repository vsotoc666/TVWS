    - **(v8, ampliado en la v9) Requerido, CFO de la SI y señal débil (M2/M9, R9-1):** el hueco propio largo (≥ 30 tramas, los dos lados) se corre en la grilla completa:
      - SIR_in **−27, −24, −10, 0 y +10 dB**;
      - ε **0.12 y 0.25**;
      - CFO de la SI **3, 30 y 100 Hz** (y el valor de MT-11 cuando exista);
      - además, SIR_in −27 dB con un DC estático del RX de −20 dB (3 y 100 Hz).

      Con el estimador de R9-1 se exige 0 fallos en ≥ 600 palabras y **SINR de control ≥ 25 dB en cada trama del hueco**. Se reporta sin exigir ε 0.5 y el caso combinado (PN 1°, 100 Hz, ε 0.25). Evidencia (§9.3 paso 5): 600/600 en todos los puntos, con mínimo por trama de 32.9 dB con ε ≤ 0.25 y de 25.1 dB con ε 0.5. La pendiente de la v8 no cumplía este criterio (Cliente −10 dB: 22.2 dB) y la media simple de la v7 tampoco (Cliente −27 dB, 30 Hz: 14.0 dB).
    - **(v7, v8, v9) Requerido (fase HD de arranque):** modelo HD fiel (propio y deseado en slots alternos, sin solape; ADC con fondo de escala fijo), con el tono restado en los slots RX y re-estimado cada ciclo con el estimador de R9-1. El control del deseado en los slots RX da **0 fallos en ≥ 1200 palabras** con SIR_in −24 y −27 dB en los dos lados, y 0 en ≥ 600 con CFO de la SI de 30 Hz. Evidencia v9: 1200/1200, 33.9-38.1 dB (§9.3 paso 5). El modelo de la v7, que solapaba el deseado con la SI, se retira como evidencia.

     7. **(v12, R12-5; reemplaza R11-3) El control del bin DC se entrega solo con W ≥ 2.** Evidencia por realización, con ε hasta 0.25 y DC del RX de −20 dB (verificador `verif11/sim/logs/w*` y `verif12/sim/`, 640 palabras por punto; mías `ESQ/logs11/w*_e25.txt`, 160 palabras). Siempre 0 fallos de decodificación:

        | W (tramas de historia de CPE) | Peor mínimo por realización, Cliente | Uso del control de esa trama | Piso exigido |
        |---|---|---|---|
        | 0 (1.ª trama tras el reinicio) | 8.5 dB (SIR_in −10 dB, 3 Hz, ε 0.25) | **No se entrega**: borrado | — (la prueba verifica que se descarta) |
        | 1 (2.ª trama) | 20.1 dB a 100 Hz, pero **13.0 dB a 300 Hz y 6.3 dB a 1000 Hz** (verificador, `verif12/sim/`) | **(v12) No se entrega**: borrado | — (la prueba verifica que se descarta) |
        | 2, 3, 5, 20 | **26.5 dB** en el peor punto (W = 2, SIR_in −27 dB, 1000 Hz, ε 0.25, DC del RX −20 dB; verificador `verif12/sim/logs/w2_*`); 28.4-29.9 dB en los demás | Se entrega | **0 fallos y ≥ 25 dB** en toda la grilla del criterio 12 (CFO de la SI 3, 30, 100, 300 y 1000 Hz) |

        - **Por qué se borran W = 0 y W = 1:** con W = 1 la CPE se extrapola desde una sola trama y el error crece con el CFO de la SI: a 1000 Hz no deja margen. Una regla sola ("W ≥ 2 o nada") evita un piso intermedio que depende del CFO, que MT-11 todavía no midió.
        - **Costo:** dos palabras de control por re-sintonía del LO de RX (VS2, captura re-sintonizada, salto, vuelta de enlace caído). El `ConfirmadorControl` pide dos recepciones concordantes y el Formato A se repite 20 veces, así que perder 2 de 20 no cambia ninguna latencia de §9.2. Durante una evacuación no hay re-sintonías del LO de RX (la VS1 no re-sintoniza y las VS2 no se solapan con la VS1, R10-4), así que el Formato A no pierde ninguna repetición. Los datos no dependen de W: la SIC de datos usa la CPE de la trama actual.
        - Con b desconocida el Cliente cae a 16-20 dB con cualquier W (`ESQ/logs10/m3/w*_bdesc`). Por eso b **no es opcional**: sale del ajuste de dos componentes (§9.3) y MT-09 verifica que es estable con el seguimiento de DC congelado. Si MT-09 no la ve estable, R9-1 se reabre.

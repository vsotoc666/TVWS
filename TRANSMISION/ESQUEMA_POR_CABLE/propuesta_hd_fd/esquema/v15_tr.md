  - **(v15, R15-1; reemplaza el punto de R14-6) Targeted Rendezvous sin bloqueo mutuo** (coherente con `README.md` §7.4). Tres fases; la última es la que garantiza el encuentro sin reloj común:
    - **Fase 1, Top 4 (rápida).**
      - **Gateway.** Con el TX ya silenciado, recorre su Top 4 en orden. Por cada canal X re-sintoniza los LO de RX y de TX a X, hace una captura de geometría VS1 de 4.17 ms con el TX silenciado y la lee con la CNN. Si X sale libre (p_X < 0.20, sin marca, L_DC ≤ 20 dB), emite balizas en X: DL normales con cabecera, uno por ciclo. **(v15, punto 11)** Hasta t_DL + 60 ms (t_DL = su último DL en A; el Cliente deja A a más tardar a t_DL + 51.7 ms), toda captura de confirmación aplica R12-1 y la exclusión por tramo respecto de A, porque el Cliente puede seguir en A con el TX habilitado. Un X excluido se re-captura después de ese instante.
      - **Cliente.** Al vencer su timeout (12 ciclos, 51.7 ms) **silencia su TX** y recorre su Top 4 en orden, ~20 ms por canal. Lo habilita recién al decodificar un DL, y responde en el UL del ciclo siguiente si T_on no entra en el del mismo ciclo. Después de K = 3 pasadas (240 ms) sin baliza pasa a la fase 3.
      - **Gateway, plazo.** Si no recibe ningún UL a los **300 ms** de empezar las balizas en X (51.7 ms de timeout más 3 pasadas de 80 ms, con margen), deja X y pasa a la fase 2.
    - **Fase 2, canal de arranque.** El Gateway confirma el canal de arranque con la misma captura y, si está libre, emite balizas ahí durante 600 ms. Si no recibe UL, pasa a la fase 3.
    - **Fase 3, recorrido común (garantiza el encuentro).** Los dos usan la lista L = canal de arranque + Top 4.
      - **El Cliente es lento.** Recorre su L (5 canales) con **D_C = 600 ms por canal**, es decir T_C = 3.0 s por vuelta, empezando por el canal de arranque.
      - **El Gateway es rápido.** Recorre L_G = canal de arranque ∪ todas las versiones de Top 4 que envió por Formato B en los últimos 10 s, con un máximo de 9 canales. Por cada canal confirma (≤ 10 ms con T_retune de 1 ms) y, si está libre, emite balizas 20 ms; si no, lo saltea. Una vuelta dura C_G ≤ 9 × 30 = 270 ms.
      - **Por qué se encuentran siempre.** D_C = 600 ms ≥ 2·C_G + 20 ms. Mientras el Cliente escucha un canal de L, el Gateway pasa por ese canal al menos 2 veces con una ráfaga completa, cualquiera sea el desfase entre los dos. L_C ⊆ L_G mientras la copia de Top 4 del Cliente tenga menos de 10 s (Format B se repite de forma continua). Si es más vieja, el canal de arranque está siempre en las dos listas. No hace falta reloj común ni alineación de fase. El Gateway nunca emite en un canal que no confirmó libre en esa vuelta.
      - Si ningún canal de L ∩ L_G está libre, nadie transmite. Es lo que pide la regulación.
    - **Al encontrarse:** el Cliente decodifica una cabecera DL y responde en el UL; el Gateway, al recibir el UL, deja de recorrer y sigue en ese canal con la secuencia de arranque (HD, M = 20, Ĥ_SI).
    - **Tiempos de reconexión (TTR) desde el último DL** [C `ESQ/ia16/tr16.py`]:

      | Caso | TTR máximo |
      |---|---|
      | Destino en el Top 4 del Cliente y oído | 51.7 + 2 pasadas = **≤ 212 ms** (con la confirmación de A de 60 ms, ≤ 252 ms) |
      | El Cliente no oye X (nodo oculto o adquisición fallida) o su Top 4 está desactualizado; canal de arranque libre | fase 2: el Cliente llega al canal de arranque a los 292 ms y el Gateway a los ≤ 360 ms; **≤ 1.0 s** |
      | Peor caso de la fase 3 (solo un canal de L libre, el último del recorrido del Cliente) | 292 ms + 600 ms + 5 × 600 ms ≈ **≤ 3.9 s** |
      | Ningún canal común libre | sin reconexión y sin emisión; se reintenta indefinidamente |

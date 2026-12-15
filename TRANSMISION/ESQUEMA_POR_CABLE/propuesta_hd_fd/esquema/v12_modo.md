7. **(v10, R10-5) `fase_vs1` en HD y concordancia con 127.**
   - En HD el Gateway pone **`fase_vs1` = 127** en todas sus cabeceras DL. La VS1 de HD es implícita (omite un DL y el Cliente calla por "UL k solo tras DL k"), así que el Cliente no necesita su fase. Además, un 127 en HD no se puede confundir con una fase FD vieja.
   - **127 = 127 cuenta como concordante**: dos cabeceras con el mismo `modo` y `fase_vs1` = 127 son concordantes. Una con 127 y otra con una fase no lo son.
   - Al pasar a FD, la 1.ª cabecera con `modo` = 1 trae la fase real. El Cliente entra a FD por la regla de respaldo y fija la fase con 2 concordantes (punto 5).
8. **(v10, R10-5; corregido en la v11 como R11-5) Vuelta a FD tras caer a HD por contaminación (sin oscilar).**
   - Tras una caída a HD por R8-4 (extensión sin éxito), el Gateway se queda en HD al menos **H = 70·2^n ciclos**, con n ∈ 0..4 (H de 301 ms a 4.8 s). Cada caída por contaminación sube n en 1 (tope 4) después de calcular su H.
   - **(v11) n baja de 1 en 1:** cada **30 VS1 FD seguidas sin marca** (≈ 4.5 s en FD) baja n en 1 (mínimo 0), y la racha vuelve a 0. La v10 ponía n = 0 con 10 VS1 limpias, y con un Cliente que contamina 1 VS1 de cada 11 eso daba 31 caídas en 60 s con H siempre de 70 ciclos (verificador).
   - **Qué corta la racha:** cualquier VS1 FD marcada por el detector, la resuelva o no la extensión. Las VS1 en HD y el tiempo fuera de FD no la cortan ni la suman. Las caídas a HD por otras causas (gate de FD, §9.6; re-estimación) no cambian n ni la racha. **(v12)** El paso a HD planificado para una captura con el TX deshabilitado (R11-4) tampoco: no es una caída por contaminación, no cambia n, y sus VS1 HD no suman ni cortan la racha. Al volver a FD sigue la racha que había.
   - Pasado H, vuelve a FD con la secuencia normal: `modo` = 1, 2 concordantes en el Cliente, respaldo R8-3 y calendario.
   - [V `ESQ/modo12.py` (copia de `verif11/modo/modo11.py` con la regla nueva), `ESQ/logs11/backoff.txt`] Caídas en 60 s según el patrón de contaminación del Cliente:

     | Patrón | siempre | 1 de cada 2 | p = 0.1 | 1 de cada 10 | 1 de cada 11 | 1 de cada 20 | 1 de cada 30 | 1 de cada 31 | p = 0.03 / 0.05 |
     |---|---|---|---|---|---|---|---|---|---|
     | v10 (n = 0 con 10 limpias; verificador, `verif11/modo/modo11.txt`) | 16 | 15 | 13-29 | 12 | **31** | — | 12 | — | — |
     | **v11 (n − 1 cada 30 limpias)** | 16 | 15 | 10-14 | 12 | **12** | 10 | 8 | 12 | 6-12 / 8-13 |

     El peor caso en todos los patrones queda en **16 caídas en 60 s**, el del Cliente que contamina siempre. Cada caída cumple la evacuación de R10-7, así que el sensado del canal activo no se pierde.

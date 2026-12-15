7. **(v10, R10-5) `fase_vs1` en HD y concordancia con 127.**
   - En HD el Gateway pone **`fase_vs1` = 127** en todas sus cabeceras DL. La VS1 de HD es implícita (omite un DL y el Cliente calla por "UL k solo tras DL k"), así que el Cliente no necesita su fase. Además, un 127 en HD no se puede confundir con una fase FD vieja.
   - **127 = 127 cuenta como concordante**: dos cabeceras con el mismo `modo` y `fase_vs1` = 127 son concordantes. Una con 127 y otra con una fase no lo son.
   - Al pasar a FD, la 1.ª cabecera con `modo` = 1 trae la fase real. El Cliente entra a FD por la regla de respaldo y fija la fase con 2 concordantes (punto 5).
8. **(v10, R10-5) Vuelta a FD tras caer a HD por contaminación (sin oscilar).**
   - Tras una caída a HD por R8-4 (extensión sin éxito), el Gateway se queda en HD al menos **H = 70·2^n ciclos**. n es el número de caídas por contaminación **anteriores a esta** desde la última racha de **10 VS1 FD seguidas sin marca**, con tope n = 4. H va de 70 ciclos (301 ms) a 1120 ciclos (4.8 s).
   - Pasado H, vuelve a FD con la secuencia normal: `modo` = 1, 2 concordantes en el Cliente, respaldo R8-3 y calendario.
   - Una racha de 10 VS1 FD sin marca (≈ 1.5 s) pone n = 0.
   - Con un Cliente que ignora siempre el calendario, el Gateway pasa a lo sumo 1 VS1 FD por cada período H en FD, y el tiempo en HD crece hasta 4.8 s por caída: en 60 s hay unas 15 caídas (4 en los primeros 4.5 s y después una cada ≈ 5 s). La vuelta a HD es la de R8-4 (evacuación ≤ 289.9 ms), así que el sensado del canal activo no se pierde en ningún momento.
   - Las caídas a HD por otras causas (gate de FD, §9.6; re-estimación) no cuentan para n.

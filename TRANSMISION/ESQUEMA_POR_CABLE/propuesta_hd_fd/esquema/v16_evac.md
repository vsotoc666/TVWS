**(v16) Tabla única de evacuación.** Reemplaza a todas las anteriores, incluida la de la v8 ("Por qué N = 1"). Condiciones: VS1 con los dos TX silenciados, FD N = 4 salvo donde se indica, VS1 HD de 2 ciclos, L_p ≤ 4.40 ms.

| # | Caso | Formato A en | **Evacuación** |
|---|---|---|---|
| 1 | FD nominal, o HD nominal: VS1 en j, A en emergencia | DL j+6 | **259.8 ms** |
| 2 | FD, confirmación R12-3 (extras desde el DL j+6): D1 con la 1.ª extra, 10 DL omitidos | DL j+16 | **281.3 ms** |
| 3 | FD, confirmación: D1 con la 2.ª extra, 12 DL omitidos | DL j+18 | **285.6 ms** |
| 4 | HD, confirmación: D1 con la 1.ª / 2.ª extra | ≤ DL j+12 / ≤ j+14 | **≤ 272.7 / ≤ 277.0 ms** |
| 5 | FD N = 4, extensión de R8-4 con éxito y A no libre (R15-4, sin extras): silencio hasta el DL j+8 / j+10 / j+12 | DL j+10 / j+12 / j+14 | **268.4 / 272.7 / 277.0 ms** |
| 6 | **FD N = 4 contaminada, extensión sin éxito**, VS1 HD de 2 ciclos en j+18, con 0 a 3 cabeceras `modo` = 0 perdidas | DL j+24 | **298.5 ms (PEOR CASO)** |
| 7 | Captura de X con el TX deshabilitado (R11-4, ≤ 8 ciclos) en curso cuando aparece el primario | — | **≤ 294.2 ms** |
| 8 | Variante FD N = 6, nominal | DL j+8 | **264.1 ms** |
| 9 | Variante N = 6, confirmación: 1.ª / 2.ª extra, 12 / 14 DL omitidos | ≤ DL j+20 / ≤ j+22 | **≤ 289.9 / ≤ 294.2 ms** |
| 10 | Variante N = 6, extensión con éxito y A no libre: silencio hasta el DL j+10 / j+12 / j+14 | DL j+12 / j+14 / j+16 | **272.7 / 277.0 / 281.3 ms** |
| 11 | Variante N = 6, extensión sin éxito: D1 directo (con una VS1 HD serían 302.9 ms) | ≤ DL j+16 | **≤ 281.3 ms** |
| 12 | Balizas del Targeted Rendezvous (R16-11): trama HD con VS1 cada 35 ciclos; con el canal no libre, el Gateway deja de emitir sin extras y sin pre-anuncio | — | **≤ 163.8 ms** (70P + 8.68 ms + L_p) |

- **El peor caso de todo el diseño es la fila 6: 298.5 ms**, en el camino de contaminación. Queda 1.5 ms bajo el objetivo de 300 ms. El máximo de los caminos sin contaminación es 294.2 ms (filas 7 y 9).
- **Las filas 2, 3, 6 y 9 dependen de L_p ≤ 4.40 ms.** Con 4.41 ms cada una pasa al DL par siguiente (+4.3 ms): la fila 6 llega a 302.9 ms y sale del objetivo. Es el requisito más ajustado de la tabla.
- Esperar la VS1 FD siguiente en vez de extender (N = 2 VS1 contaminadas) daría ≈ 404 ms. No se usa.
- Origen de las cifras: `ESQ/ia15/t15.py`, `ESQ/ia16/` y verificador `verif15/logs/t15v.txt`, `verif16/misc/t16v.py` [C].

**Evacuación con el cambio de modo (R9-8, recalculada en la v10 como R10-7).** Cifras del modelo de eventos del verificador (`verif10/modo/evac10.txt`, `modo10.txt`), que reemplazan las estimaciones de la v9 (≈ 289 / 293 ms):

| Caso | Fin de la captura desde el inicio de la VS1 (j) | Evacuación (peor) |
|---|---|---|
| Nominal FD: VS1 en j, captura en el silencio común, Formato A desde el DL j+4 | 7.36 ms | **255.5 ms** |
| Nominal HD (VS1 implícita, un DL omitido) | 4.10 ms | 251.2 ms |
| Extensión sin éxito, `modo` = 0 y **VS1 HD en j+18** (tolera hasta 2 cabeceras `modo` = 0 perdidas) | 42.86 ms | **289.9 ms** |
| Ídem con la VS1 HD en j+16 (la v9 implícita; tolera solo 1 cabecera perdida) | 38.55 ms | 285.6 ms |
| Esperar la VS1 FD siguiente (equivale a N = 2) | — | ≈ 400 ms |

- **(v10) La VS1 HD tras una extensión sin éxito se hace en la trama j+18** (el Gateway omite el DL HD de la trama j+18). Con j+16, perder 2 cabeceras `modo` = 0 deja al Cliente transmitiendo en la ventana (captura inválida, `modo10.txt`). Con j+18, la captura es válida con 0, 1 o 2 cabeceras perdidas. Cuesta 4.3 ms sobre j+16 y queda en **289.9 ms < 300 ms**.
- Con 3 cabeceras `modo` = 0 perdidas seguidas, la VS1 HD de j+18 sale contaminada: el detector la marca y el Gateway repite la VS1 HD **omitiendo los DL j+20 y j+22**. Evacuación **298.5 ms** (verificador, `verif11/modo/`; la v10 decía 295.3 ms por un error mío de cuenta). Queda bajo 300 ms con 1.5 ms de margen, y es un caso de falla. Perder 3 cabeceras seguidas con la SNR del enlace es un caso de falla, acotado igual por N_conf (el Cliente deja el UL FD a más tardar 4 tramas DL después de la última cabecera).
- Si la VS1 en HD también sale contaminada sin pérdidas de cabecera, el Cliente no cumple ninguna regla: el Gateway deja de transmitir DL (con el TX habilitado), y el Cliente calla a más tardar al vencer el timeout de enlace caído (24 tramas = 51.7 ms). Ese caso es de falla y no entra en el presupuesto.
- Las VS2 no entran en el cálculo: no se solapan con una VS1 y la separación de R10-4 solo restringe D0 contra D0.

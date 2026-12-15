Formato: `modelos_v3` / `modelos_v3b_ens`, "crudo → con R12-1 y (b)". "Excluido" = X tiene un bin tapado en su ventana y no se libera (cuenta 0 por regla); entre paréntesis, lo que daría la máscara sin la exclusión.

| Escenario (A = activo; posiciones tapadas respecto del LO) | X con ISDB-Tb −8 dB | X con ISDB-Tb −6 dB | X con NTSC −8 dB | X sin primario: sigue libre |
|---|---|---|---|---|
| Re-sintonizada en X, k = 2, alias de 60 dB (−6.43 MHz) | 1 / 5 → **0 / 0** | 0 / 0 → 0 / 0 | 60 / 30 → **0 / 0** | 0 / 0 |
| Ídem, alias de 70 dB | 56 / 60 → **0 / 0** | 32 / 53 → **0 / 0** | 58 / 60 → **0 / 0** | 0 / 0 |
| Ídem, alias de 70 dB + UL de 25 dB | 18 / 60 → **0 / 0** | 0 / 48 → 0 / 0 | 57 / 60 → **0 / 0** | 0 / 0 |
| k = 4, alias de 60 dB (+5.57 MHz): **excluido** | 2 / 5 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 3 → 0 / 0 (sin exclusión: 9 / 0) | excluido |
| k = 4, alias de 70 dB: excluido | 33 / 60 → 0 / 0 | 4 / 51 → 0 / 0 | 59 / 60 → 0 / 0 | excluido |
| k = 5, alias de 60 dB (−6.86 MHz) | 1 / 4 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 11 → 10 / 0 | 0 / 0 |
| k = 5, alias de 70 dB | 55 / 60 → **0 / 0** | 27 / 54 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 0 |
| k = 8, alias de 60 dB (−7.30 MHz) | 2 / 3 → 0 / 0 | 0 / 0 → 0 / 0 | 60 / 7 → 13 / 0 | 0 / 6 |
| k = 8, alias de 70 dB | 57 / 60 → **0 / 0** | 19 / 51 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 0 |
| k = 11, alias de 70 dB (−7.73 MHz) | 54 / 60 → **0 / 0** | 12 / 53 → 0 / 0 | 60 / 60 → **0 / 0** | 0 / 1 |
| VS2 con A a +21 MHz, alias de 60 dB (+2.57 MHz; X a −3): **excluido** | 20 / 29 → 0 / 0 | 0 / 0 → 0 / 0 | 47 / 9 → 0 / 0 (sin exclusión: 3 / 0) | excluido |
| Ídem, alias de 70 dB: excluido | 11 / 39 → 0 / 0 | 5 / 20 → 0 / 0 | 18 / 28 → 0 / 0 | excluido |
| Ídem, alias de 70 dB + UL de 25 dB: excluido | 24 / 42 → 0 / 0 | 7 / 27 → 0 / 0 | 29 / 5 → 0 / 0 | excluido |
| VS2 con A parcial en +9 MHz (fracción 0.43; tapa +9.0 y la parte plegada en −9.43), fuga de 60 dB | 11 / 26 → **0 / 0** | 0 / 2 → 0 / 0 | 45 / 7 → **0 / 0** | 3 / 2 |
| Ídem, fuga de 70 dB + UL de 25 dB | 29 / 44 → **0 / 0** | 6 / 20 → 0 / 0 | 32 / 6 → **0 / 0** | 0 / 0 |
| VS1, UL de 25 dB en A | 8 / 58 → **0 / 0** | 0 / 6 → 0 / 0 | 12 / 1 → 0 / 0 | 0 / 0 (A no libre) |
| VS1, ISDB-Tb de 30 dB en A + UL de 25 dB (el detector no marca) | 33 / 60 → **0 / 0** | 1 / 13 → 0 / 0 | 37 / 0 → 0 / 0 | 0 / 0 (A no libre) |
| VS2, fuga de 60 dB + UL de 25 dB en A (+3) | 32 / 9 → 0 / 0 | 2 / 0 → 0 / 0 | 56 / 1 → 0 / 0 | 0 / 0 (marcada) |
| VS2, fuga de 70 dB en A | 10 / 42 → 0 / 0 | 1 / 12 → 0 / 0 | 19 / 33 → 0 / 0 | 0 / 0 |
| **Referencias sin emisión propia fuerte:** VS1 | 1 / 1 → 0 / 1 | 0 / 0 | 8 / 34 → 6 / 33 | 60 / 60 |
| VS2 | 8 / 20 → 3 / 3 | 0 / 0 | 45 / 17 → 55 / 18 | 60 / 60 |
| Re-sintonizada, k = 2, alias de 30 dB | 0 / 0 | 0 / 0 | 54 / 1 → 60 / 1 | 60 / 60 |

- **Con R12-1 y (b), un X con ISDB-Tb de −8 o −6 dB sale libre en 0/60 en todos los escenarios con emisión propia**, con los dos modelos. Con la regla de la v11 (solo A directo) los casos de alias daban lo mismo que el crudo: 56/60 y 60/60 con k = 2 y 70 dB, 55/60 y 60/60 con k = 5, 54/60 y 60/60 con k = 11.
- **NTSC de −8 dB:** con emisión propia, 0-13/60 con `modelos_v3` y 0/60 con el ensamble. Es menos que la referencia sin emisión del mismo modelo (6-60/60 según la geometría): el límite es la Pd de `modelos_v3` con NTSC débil, no la regla (pedido a IA, §12.3).
- **La exclusión hace falta:** con k = 4 y con A a +21 MHz, tapar sin excluir deja a X libre con NTSC −8 dB en 9/60 y 3/60 (`modelos_v3`), porque la zona tapada se come el borde de su ventana.
- **Costo:** con un alias de 60-70 dB tapado a 6.4-7.7 MHz de X, X sin primario sigue libre solo en 0-6/60 (el derrame fuera de ±3.2 MHz lo hace ver ocupado). Esos canales esperan a MT-09, a la captura con el TX deshabilitado o a un salto. A los 30 dB del escenario de referencia no hay costo (60/60).

**Evidencia de (d) (v14, R14-1 y R14-4)** [V `ESQ/ia15/pa15.py`, VS1 de 4.17 ms con el LO en el centro de A, los dos ONNX del repo en solo lectura (`~/envs/IA`), generadores y modelos de ruido de fase de `verif14/ia/g14v.py`: Wiener 0.5° y 2° con −140 dBc/Hz, y los tres perfiles de PLL del verificador (`pll`, meseta −100 dBc/Hz hasta 150 kHz, 0.23° rms; `plld`, 0.14°; `plld2`, −109 dBc/Hz, ~0.19°, dos LO no correlados). Logs en `ESQ/ia15/logs/`: `fuga_*.txt`, `prim.txt` y `mix_*.txt`]:

- **Sin primario, con la fuga residual que deje el silencio** (150 VS1 por punto). Fracción de VS1 con A no libre, `modelos_v3` / ensamble:

  | Fuga residual en DC | Wiener 0.5° y 2° | `plld` y `plld2` | `pll` (el más pesimista de los simulados) |
  |---|---|---|---|
  | 5, 10, 15, 20 dB | 0 / 0 | 0 / 0 | 0 / 0 |
  | 25 dB | 0 / 0 | 0 / 0 | 0 / **0.47** |
  | 30 dB | 0 / 0 | 0 / 0 | 0.08 / **0.39** |

  Con ≤ 20 dB: 0 de 3000 VS1 por ONNX (4 niveles × 5 modelos × 150; cota 95 % 1.0·10⁻³ por VS1). El perfil `pll` es el más pesimista de los simulados, no un peor caso garantizado: por eso MT-09 exige 10 dB de margen bajo la guarda (§14).
- **Un primario débil con fuga residual** (100 VS1 por punto, `pll` y `plld2`). Fracción no libre, `modelos_v3` / ensamble:

  | Primario en A | Sin fuga | 10 dB | 20 dB | 30 dB | 45 dB |
  |---|---|---|---|---|---|
  | ISDB-Tb −8 dB | 1.00 / 0.99 | 1.00 / 0.99 | 0.98-1.00 / 0.99 | 0.99-1.00 / 0.94-1.00 | 1.00 / 1.00 |
  | ISDB-Tb −6, −4 dB | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 0.99-1.00 | 1.00 / 0.99-1.00 |
  | NTSC −8 dB | 0.00 / 1.00 | 0.00-0.02 / 1.00 | 0.03-0.29 / 1.00 | 0.67-1.00 / 1.00 | 1.00 / **0.05**-1.00 |
  | NTSC −6 dB | 0.61 / 1.00 | 0.56-0.63 / 1.00 | 0.66-0.98 / 1.00 | 1.00 / 1.00 | 1.00 / 0.96-1.00 |
  | NTSC −4 dB | 0.97 / 1.00 | 0.98-0.99 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |

  - Hasta 20 dB la fuga no baja la detección de ningún primario, con ninguno de los dos modelos (la diferencia de 0.98 contra 1.00 es de 2 VS1 en 100).
  - A 45 dB el ensamble pierde un NTSC de −8 dB (1.00 → 0.05 con `plld2`), y la p_A media del ensamble cae de 0.95 a 0.18-0.56 en varios casos. La CNN no es monótona frente a un tono fuerte en DC.
  - Por eso la guarda está en 20 dB, y por eso la opción S saca la fuga del aire en lugar de corregirla.
  - El NTSC débil con `modelos_v3` es la limitación de Pd ya conocida (pedido a IA, §12.3), no un efecto de la fuga.
- **Primario fuerte en A, sin fuga** (60 VS1 por punto): ISDB-Tb y NTSC de +30, +55, +62, +65 y +70 dB dan 60/60 no libres y 60/60 de emergencia con los dos ONNX (D1 en la misma VS1). L_DC del ISDB-Tb: 13.7 / 38.5 / 45.7 / 48.9 / 53.7 dB (SNR − 16.3 dB, igual que el verificador); del NTSC: 2.2 / 27.2 / 34.2 / 37.1 / 42.1 dB. Desde +55 dB los dos pasan la guarda, que también da "no libre". **Es el caso del bloqueante B1: ahora A se juzga siempre, y sale no libre por las dos vías.**
- **Primario débil sin fuga** (la Pd de A con S, sin máscara): ISDB-Tb −8 / −6 / −4 / 0 dB, 0.97-0.98 / 1 / 1 / 1 no libre. Es la Pd sin el hueco de ±0.5 MHz de la v13, que la corría unos 2 dB.
- **Corrección de la v13.** La v13 decía "sin primario, 0 D1 en 10 s en todo el rango" y que los umbrales salían "del modelo de fuga más pesimista que se simuló (Wiener 2°)". Las dos frases eran falsas: con el perfil de PLL `plld2`, la máscara de ±0.5 MHz da A no libre en el 69-100 % de las VS1 a 43-44.9 dB sin primario, con D1 en el 69-100 % de las corridas de 10 s, y Wiener 2° no era el más pesimista (verificador, `verif14/logs/d1sim.txt` y `pa14v_nada.txt`). Las dos frases se retiran junto con R13-1.

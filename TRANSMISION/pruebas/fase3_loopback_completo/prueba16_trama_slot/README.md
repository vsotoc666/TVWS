# Prueba 16 — Trama de slot completa (Fase 3, sin SDR)

**Estado:** ✅ Aprobada 10/12/2026, 25/25 casos.

## Qué valida

Que la estructura de slot cerrada el 10/12/2026 (`README.md` raíz §5.4)
funciona de punta a punta sobre un canal sintético con:

- retardo desconocido;
- CFO de 0.08 subportadoras;
- fase arbitraria;
- multitrayecto dentro del CP (eco a 9 muestras, −9 dB);
- ruido blanco a 20 dB.

| n | Contenido |
|---|---|
| 0 | Preámbulo Schmidl-Cox, PRBS-9 distinto para DL y UL |
| 1 | Cabecera PHY (9 bytes con CRC, N_frames 0-4, FEC 1/2, repetida) |
| 2..19 | Datos: frames MAC enteros con su FEC (BPSK 1/2 en esta referencia) |
| 1..11 | Mensaje de control en #254/#255/#257 |
| 12..19 | Referencia de control (1, 1, 1) |

## Casos

1. Estructura: 20 símbolos y 12 800 muestras.
2. DC (#256) nulo en los 20 símbolos.
3. Referencia de control a +3 dB en n = 12..19.
4. Preámbulo con dos mitades idénticas.
5. Cabecera PHY: ida y vuelta con CRC.
6. Capacidad de datos: 7198 bits codificados por slot.
7. Canal sintético:
   - detección del preámbulo DL;
   - CFO estimado con error < 0.01 subportadoras;
   - cabecera decodificada;
   - palabra de control recuperada;
   - 2 frames MAC bit a bit con CRC válido;
   - SNR por pilotos dentro de 1.5 dB del teórico.
8. SNR por pilotos en canal plano a 10, 20 y 30 dB: error < 1 dB.
9. Un receptor que espera UL no se sincroniza con un preámbulo DL.
10. Con solo ruido no hay detección.
11. Slot solo de control (N_frames = 0): cabecera y Formato A recuperados.
12. Preámbulo UL 1.5 veces más fuerte seguido del DL en el mismo buffer: se sincroniza con el DL.
13. Fuga DC del mismo nivel que la señal: detecta y recupera.
14. CFO de ±0.45 subportadoras.
15. Buffer que empieza a mitad del CP del preámbulo.
16. Cabecera PHY a SNR de 5 dB.
17. Cabeceras con CRC válido pero incoherentes: rechazadas.

## Uso

```bash
~/envs/SDR/bin/python test_trama_slot.py
```

## Piezas

- `trama_slot.py`:
  - `simbolo_preambulo`, `sincronizar` (Schmidl-Cox normalizado por la energía de ambas mitades, más correlación cruzada con el preámbulo de la dirección esperada);
  - `codificar_cabecera` / `decodificar_cabecera`;
  - `armar_slot`, `demodular_slot`;
  - ecualización LS con interpolación lineal;
  - `snr_pilotos_db` (dejando uno afuera).
- Reutiliza las constantes de `ofdm_symbol.py` (Prueba 10), el FEC (Prueba 5), el CRC MAC (Prueba 4) y `SDR/inband_control.py`.

## Límites

- Datos solo en BPSK 1/2. La cabecera ya declara QPSK/16-QAM y 3/4.
- Python puro, no un bloque GNU Radio.
- CFO entero (> ±0.5 subportadoras) no se estima. Con ±1 ppm por nodo el CFO máximo es ~0.12 subportadoras.
- El ruido es AWGN; la fuga DC se modela solo como una constante. La fuga DC real, la imagen IQ y la autointerferencia full-duplex se miden en banco (MT-09, MT-21).
- La cabecera tiene protección desigual (17 de 208 bits con una sola copia).

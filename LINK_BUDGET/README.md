# Calculadora de Link Budget — TVWS

> **Fuente única de verdad para cifras de link budget** (EIRP, NF,
> sensibilidad, margen DL/UL). Ningún otro documento mantiene su propia
> copia editable: si cambia un parámetro (potencia, antena, LNA/PA,
> distancia, modulación), se corre esta herramienta y se actualiza el
> snapshot de `README.md` §9.1. Los parámetros de hardware salen de
> `SPECS EQUIPOS/`.

Calcula Downlink, Uplink y la autointerferencia TX→RX, y exporta el resumen.

## Uso

```bash
cd LINK_BUDGET
pip install -r requirements.txt
streamlit run app.py
```

Se abre en el navegador (por defecto `http://localhost:8501`). Todos los
parámetros son editables desde la interfaz; cada campo tiene un tooltip (ícono
`?`) con su valor por defecto y de dónde sale (documento + sección, o
"estimado" si el proyecto no lo documenta con una cifra explícita).

## Estructura

- `core.py` — motor de cálculo puro (sin dependencia de Streamlit): fórmulas
  de FSPL, cascada de ruido de Friis, EIRP, sensibilidad y margen. Reutilizable
  desde un script o notebook si se necesita fuera de la interfaz.
- `app.py` — interfaz Streamlit sobre `core.py`.

## Qué incluye

- **Downlink y Uplink completos**, con cadena TX (SDR → pigtail → PA opcional
  → cable → GDT opcional → antena, GDT en 0 dB por defecto — ver nota abajo)
  y cadena RX (antena → pérdida antes del LNA → LNA → cable → pigtail → SDR)
  totalmente editables.
- **Autointerferencia full-duplex** (TX propio hacia RX propio, mismo nodo) —
  el riesgo #1 documentado en `claudedocs/riesgos_arquitectura_transmision.md`.
- **Modulación configurable** (BPSK/QPSK/16-QAM, SNR mínimo editable) — el
  margen y la sensibilidad se recalculan para cualquier combinación.
- **Exportación** del resumen a CSV o tabla Markdown, lista para pegar en un
  documento si se decide actualizar las cifras oficiales.

## Verificado contra el proyecto

Con los valores por defecto (PA "OEM 2W 1-900MHz" con P1dB 32 dBm y backoff
7.5 dB en ambos nodos, LPDA de 5 dBi, LNA Nooelec LaNA de 20 dB / 0.9 dB de
NF, 4 km, sin GDT, sin pérdida NLOS porque un estudio de sitio confirmó LOS
el 05/09/2026), el motor da (dentro de ~0.1 dB):

- EIRP DL = UL: +28.8 dBm (salida promedio del PA +24.5 dBm)
- Pérdida de trayecto: 100.0 dB (FSPL a 4 km y 600 MHz)
- NF de sistema: ~0.94 dB
- Margen a 4 km: **BPSK +34.5 dB, QPSK +31.5 dB, 16-QAM +25.5 dB**, ambas
  direcciones
- Potencia conducida a la antena ~23.8 dBm → PSD ≈ 6.0-6.5 dBm/100 kHz,
  dentro del límite legal de 12.6 dBm/100 kHz con ~6.1-6.6 dB de margen
  (`claudedocs/cumplimiento_normativo_tvws.md`, Problema 4)

Los tres modos cierran con margen amplio incluso reservando ~10 dB de
fading (sin medir, `claudedocs/arquitectura_enlace_datos.md` §6). La
modulación en operación la decide el SNR medido del enlace, no este cálculo.

`perdida_nlos_db` y `perdida_gdt_db` siguen como campos para explorar
escenarios hipotéticos; por defecto valen 0.

**Posición del LNA.** El NF de sistema documentado solo se reproduce si el
LNA va en la boca de la antena, antes del tramo largo de LMR-400, como fija
`claudedocs/estructura_fisica_instalacion.md` §3.2. Si se instalara después
del cable largo, el NF subiría a ~1.3-1.9 dB: usar el campo **"Pérdida
cable ANTES del LNA"** para explorarlo.

Ver la pestaña **"ℹ️ Ayuda / fórmulas"** dentro de la app para las fórmulas
completas y qué está documentado vs. estimado.

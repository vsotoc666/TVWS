# SpectralSense — IA de Sensado Espectral para Radio Cognitiva TVWS

Módulo de inteligencia artificial del proyecto **Radio Cognitiva TVWS**, desarrollado por el Grupo de Investigación VRI 2024–2026, Facultad de Ingeniería Eléctrica y Electrónica (IITMC), Universidad Nacional de Ingeniería, Lima, Perú.

Este repositorio contiene la red neuronal convolucional (CNN) que detecta canales de TV White Space (TVWS) libres en la banda UHF peruana 470–698 MHz, su pipeline de entrenamiento, y su despliegue en el nodo Gateway del sistema.

---

## Tabla de contenidos

- [Contexto del sistema](#contexto-del-sistema)
- [Arquitectura del modelo](#arquitectura-del-modelo)
- [Formato de entrada y salida](#formato-de-entrada-y-salida)
- [Hardware del Gateway](#hardware-del-gateway)
- [Pipeline de inferencia en campo](#pipeline-de-inferencia-en-campo)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Instalación](#instalación)
- [Uso rápido](#uso-rápido)
- [Métricas del modelo](#métricas-del-modelo)
- [Roadmap](#roadmap)

---

## Contexto del sistema

El proyecto implementa un enlace de radio cognitiva punto a punto para llevar conectividad a comunidades rurales aisladas, usando espectro TVWS como recurso secundario no licenciado.

```
[Fibra óptica]
      │
┌─────▼──────────────────────────────┐
│      NODO GATEWAY                   │
│  PC Intel Core Ultra 5 225          │
│  bladeRF 2.0 xA4 (TX/RX + sensado)  │
│  ◄── ESTE MÓDULO CORRE AQUÍ ──►     │
│  CNN + CognitiveEngine              │
└─────────────┬────────────────────────┘
              │ Enlace OFDM 6 MHz TDD (datos), 4 km
              │ Control in-band: subportadoras OFDM #254/256/257
              │ (sin canal fuera de banda — LoRa eliminado del diseño)
┌─────────────▼────────────────────────┐
│      NODO CLIENTE                    │
│  bladeRF 2.0 xA4 — solo demodula     │
│  Sin IA — ejecuta órdenes de salto   │
└────────────────────────────────────────┘
```

> **Modelo v3 (07/12/2026), por la reformulación del 09/11/2026.** RX1 y RX2
> del bladeRF comparten oscilador local y tasa de muestreo
> (`SPECS EQUIPOS/SDR_ENLACE`, §"Restricciones de arquitectura"), así que el
> barrido continuo de 5 sub-bandas de 56 MHz del modelo v2 no es posible en
> campo. El sensado se hace en ventanas de silencio del TDD con capturas de
> 18.432 MHz (`claudedocs/arquitectura_enlace_datos.md` §2.5). El código de
> este módulo ya implementa ese formato; el v2 queda en el historial de git y
> en `modelos/` (sin tocar) como referencia.

Toda la inteligencia del sistema reside en el Gateway. El modelo clasifica una captura de 18.432 MHz por inferencia: en una **VS1** (cada ~150 ms, LO en el centro del canal activo, ~4.17 ms) ve el canal activo y sus dos vecinos; en una **VS2** (anunciada con el Formato D, LO en el borde entre dos canales, 1 ms por posición) ve dos canales completos y los bordes de los vecinos. `SpectralOccupancyMap` arma el mapa de los canales 14–51 que consume el `CognitiveEngine`.

---

## Arquitectura del modelo

**SpectralSenseCNN v3** — CNN 1D totalmente convolucional con dos cabezas por tramo. El modelo no sabe de canales: da una salida por tramo de 192 kHz y `agrupar_por_canal` (en `nucleo.py`) las combina según la geometría de la captura.

```
Input: 384 puntos = PSD de 18.432 MHz (48 kHz/punto) en dB sobre el piso calibrado
   │
Bloque 1 — Conv1D(32, k=101) → BN → ReLU → MaxPool(2)        [silueta, ~4.8 MHz]
Bloque 2 — Conv1D(64, k=9) ×2 → BN → ReLU → MaxPool(2)       [textura intra-canal]  → 96 tramos
Bloque 3 — Conv1D(96, k=5) + Conv1D(96, k=5, dilatación 4)   [contexto entre canales, ~3 MHz]
Tronco   — Conv1D 1×1 (64) → BN → ReLU → Dropout(0.3)        [mismos pesos en cada tramo]
   ├──▶ cabeza_ocupacion: Conv1D 1×1 → logit por tramo (96,)
   └──▶ cabeza_margen:    Conv1D 1×1 → margen por tramo (96,)

Fuera del grafo ONNX — agrupar_por_canal(logits, margen, máscara del canal):
   ocupación del canal = log-media-exp de sus tramos (máximo suave, conservador)
   margen del canal    = media de sus tramos
   máscara             = centro ± 2.8 MHz, sin la zona DC (±0.2 MHz) ni fuera de ±8.6 MHz
```

**~143 000 parámetros** · **~28 KB en ONNX**

### Por qué esta arquitectura

| Decisión | Justificación |
|---|---|
| Captura de 18.432 MHz, FFT de 384 | Es la tasa de interfaz fija del bladeRF (RX2 no puede usar otra tasa que RX1). 384 puntos dan 48 kHz/punto y exactamente 125 puntos por canal de 6 MHz |
| Welch sobre toda la captura | La v2 usaba 20 segmentos fijos y descartaba el 87 % de una VS1. Con 50 % de solape, la fluctuación por punto baja a ~0.4 dB (VS1) y ~0.8 dB (VS2) |
| dB sobre un piso calibrado, no percentiles | Con 2 canales por captura, si ambos están ocupados la normalización relativa deja una captura plana que se parece a ruido y el canal se declararía libre. El piso se mide una vez por ganancia (RX2 con ganancia fija y una carga de 50 Ω); incluye la forma del filtro del AD9361 |
| Salida por tramos + agrupación por máscara | Un solo modelo para VS1, VS2 y canales vistos a medias. Se entrena con etiquetas por canal (las del RNF sirven) porque la pérdida se aplica después de agrupar. Generaliza el pooling posicional de la v2 |
| Máximo suave para agrupar | Un tramo con evidencia fuerte pesa más que muchos limpios: falla hacia el lado seguro (declarar ocupado) |
| Margen = −10·log10(1 + potencia sobre el piso) | En la v2, la etiqueta de margen de los canales libres era un número al azar que no dependía de la entrada. Ahora es medible: 0 = canal limpio, negativo = hay potencia (del primario o residual de vecinos). Solo ordena candidatos; la modulación se elige por el SNR medido del enlace |
| Canales 14–51 | El 52 está fuera de la banda legal (`claudedocs/espectro_tv_digital_peru.md` §7.1). El 37 se sensa; la autorización la decide la base de datos |

---

## Formato de entrada y salida

### Geometría de las capturas

| Ventana | LO | Duración | Canales con etiqueta (offset del centro respecto al LO) |
|---|---|---|---|
| VS2 | Borde entre dos canales: 476 + 12k MHz, k = 0…18 (19 posiciones, `POSICIONES_VS2`) | 1 ms (18 432 muestras) | −9 (43 % visible), −3 y +3 (completos), +9 (43 %) |
| VS1 | Centro del canal activo | ~4.17 ms (76 800 muestras) | −6 (96 %), 0 (completo, sin la zona DC), +6 (96 %) |

Solo las lecturas con ≥90 % visible (`FRACCION_DECISION`) deciden el estado de un canal. Las demás quedan como `evidencia_parcial` (útil para el `Power_Flag`) y nunca liberan un canal.

### Salida por captura (`ChannelClassifier.classify_captura(iq, f_centro_mhz, piso_db)`)

```python
{
    "canales": {
        30: {"prob_ocupado": 0.02, "margen_db": -0.1, "fraccion": 1.0,  "decide": True,  "estado": "libre"},
        31: {"prob_ocupado": 0.99, "margen_db": -24.0, "fraccion": 1.0, "decide": True,  "estado": "emergencia"},
        29: {"prob_ocupado": 0.10, "margen_db": -0.3, "fraccion": 0.43, "decide": False, "estado": "libre"},
        # ...
    },
    "inference_ms": 0.3,
}
```

`estado`: `libre` (p < 0.20), `ocupado`, `sospechoso` (p ≥ 0.65 → VS1 extra para confirmar) o `emergencia` (p ≥ 0.95 → salto inmediato), para el disparador D1 del `CognitiveEngine`.

### Mapa (`SpectralOccupancyMap.mapa_actual`)

```python
{
    "canales": {30: {"prob_ocupado": 0.02, "margen_db": -0.1, "libre": True, "estado": "libre",
                     "antiguedad_ms": 140.0, "fuente": "VS1"}, ...},   # 14-51
    "libres_por_indice": [30, ...],     # SIN preordenar por política
    "sin_lectura":       [14, 15, ...], # nunca sensados en forma completa
    "evidencia_parcial": {29: {"prob_ocupado": 0.10, "antiguedad_ms": 900.0}},
}
```

La frescura varía mucho por nivel (canal activo ~150 ms, Top 4 ~1–2 s, banda completa ~10–30 s), por eso cada canal lleva antigüedad y fuente. El ranking (`lowest_free`/`max_margin`/`least_used`) y la codificación de los Formatos A/B son del `CognitiveEngine` (para el Formato A usar `SDR.inband_control.InbandPacketBuilder.build_format_a_canal`, que convierte canal → ID y valida `t_hop` en ciclos TDD).

---

## Hardware del Gateway

| Componente | Especificación |
|---|---|
| Modelo | OptiWork SFF 3050 |
| CPU | Intel Core Ultra 5 225 (10 núcleos, hasta 4.9 GHz) |
| RAM | 32 GB DDR5 4800 MHz |
| Almacenamiento | 1 TB SSD |
| GPU | Intel Graphics integrada (Xe-LPG) |
| Red | LAN Gigabit Ethernet |
| SO objetivo | **Ubuntu 22.04 LTS** (re-instalar; el equipo trae 25.04 no-LTS) |
| SDR | bladeRF 2.0 micro xA4 — USB 3.0, full-duplex 2TX/2RX |

### Sobre la inferencia y la GPU

El modelo es lo bastante liviano (<1 ms por captura en CPU) que **no necesita aceleración por GPU**: una VS1 deja ~150 ms entre capturas. `ChannelClassifier` usa `CPUExecutionProvider` de ONNX Runtime por defecto.

Si en el futuro se quisiera acelerar por hardware, la ruta correcta en Linux + Intel es **OpenVINO Execution Provider** (no DirectML, que es exclusivo de Windows):

```bash
pip install onnxruntime-openvino
```

El código detecta automáticamente si `OpenVINOExecutionProvider` está disponible y lo usa; si no, cae en CPU sin error.

---

## Pipeline de inferencia en campo

```
┌───────────────────────────────────────────────────────────────────────┐
│  SpectralSensor (Capa 2) — por cada ventana de silencio                │
│                                                                        │
│  1. VS1 (cada ~150 ms, sin re-sintonía) o VS2 (anunciada, re-sintoniza)│
│  2. bladeRF RX2 a 18.432 MSPS, ganancia fija → mensaje `captura`       │
│  3. iq_a_entrada: Welch 384 pts → DC → dB sobre el piso calibrado      │
│  4. ChannelClassifier.classify_captura (llamada síncrona, <1 ms)       │
│  5. SpectralOccupancyMap.actualizar(resultado, t, "VS1"/"VS2")         │
│  6. mensaje `mapa_actualizado` → CognitiveEngine (D1, Top 4, Formatos)  │
└───────────────────────────────────────────────────────────────────────┘
```

Interfaces entre capas en `claudedocs/arquitectura_transmision_datos.md`. No hay canal de control fuera de banda (LoRa fue eliminado del diseño).

---

## Estructura del repositorio

```
IA/
├── README.md                      # este archivo
├── pipeline_dataset_v2.md         # pipeline de recolección y construcción del dataset (captura real RTL-SDR)
│
├── nucleo.py                      # constantes, geometría de captura, PSD, modelo por tramos, agrupación, pérdidas (+ legado v2)
├── inferencia.py                  # ChannelClassifier (ONNX, una captura de 18.432 MHz) + SpectralOccupancyMap
├── entrenamiento.py                # TVWSDataset v3, bucle de entrenamiento, exportación ONNX (CLI)
├── generar_dataset_sintetico.py   # generador sintético v3 a nivel I/Q (VS1/VS2, ISDB-Tb, NTSC opcional)
├── evaluar_modelo.py              # evaluación: Pd vs SNR, CNN vs detector de energía, latencia
├── analizar_entrenamiento.py      # gráficas de loss/AUC/F1 desde historial.json
│
├── herramientas/
│   ├── escanear_tvws.sh           # barrido ancho (rtl_power) + captura I/Q puntual (rtl_sdr) con el NESDR SMArt v5
│   ├── analizar_barrido.py        # mapea un barrido a los 39 canales del proyecto (14-52), QA de ocupación
│   ├── etiquetar_rnf.py           # etiqueta capturas .iq contra un CSV del RNF -> .npz (formato v2 de legado, solo QA)
│   ├── rnf_web.py                 # consulta en vivo al RNF (rnf.mtc.gob.pe) para distritos de Lima provincia
│   ├── recolector_app.py          # GUI (tkinter) de campo: barrido+espectro, RNF, captura+etiquetado, inventario
│   └── requirements.txt           # requests -- instalar en el mismo entorno que nucleo.py
│
├── dataset/                       # (real, Fase 1) train/val/test en .npz — formato per-canal
├── dataset_real/                  # (real, en progreso) sesiones reales etiquetadas + CSVs de RNF consultados
├── modelos/                       # modelo v2 de referencia (56 MHz), sin tocar
├── modelos_v3/                    # (generado) checkpoint, ONNX e historial del modelo v3
├── dataset_v3/                    # (generado) dataset sintético v3, regenerable con semilla 42
└── graficas_eval_v3/              # (generado) evaluacion.json y pd_vs_snr.png
```

`IA/herramientas/recolector_app.py` es la interfaz de campo recomendada para recolectar el dataset real (reemplaza correr `escanear_tvws.sh`/`etiquetar_rnf.py` a mano repetidamente) — ver uso rápido §5. `construir_dataset.py` (split train/val/test por sesión, sobre lo que ya junta `recolector_app.py`) sigue sin implementarse.

---

## Instalación

Requiere Python 3.11 o 3.12 (evitar 3.13/3.14 — varias dependencias científicas aún no publican wheels precompiladas para esas versiones).

```bash
git clone <url-del-repo>
cd TVWS

python3.11 -m venv venv
source venv/bin/activate        # Linux/macOS
# venv\Scripts\Activate.ps1     # Windows PowerShell

pip install -r requirements.txt
cd IA
```

En Linux, para captura con RTL-SDR (Fase 1, todavía no implementado en este repo):

```bash
sudo apt install librtlsdr-dev rtl-sdr
sudo cp /usr/lib/udev/rules.d/rtl-sdr.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

---

## Uso rápido

### 1. Generar dataset (sintético, para pruebas sin hardware)

```bash
python generar_dataset_sintetico.py --n_muestras 12000 --salida ./dataset_v3 --visualizar

# Opcional: 15 % de los canales ocupados con TV analógica NTSC-M (default: 0, solo ISDB-Tb)
python generar_dataset_sintetico.py --n_muestras 12000 --prob_ntsc 0.15 --salida ./dataset_v3_ntsc
```

Cada `.npz` guarda `psd_rel_db` (384 puntos, dB sobre el piso), `geometria` (0 VS2, 1 VS1), y por slot `offsets`, `etiquetas`, `margen_db`, `snr_db`, `fraccion` y `tipo_senal` (-1 sin slot, 0 libre, 1 ISDB-Tb, 2 NTSC-M).

### 2. Entrenar

```bash
python entrenamiento.py --modo entrenar --dataset ./dataset_v3 --salida ./modelos_v3 --epocas 60
```

Exporta automáticamente a ONNX al finalizar. `--modo test` es el smoke test (modelo sin entrenar, export ONNX y una captura sintética de punta a punta).

### 3. Evaluar

```bash
MPLBACKEND=Agg python evaluar_modelo.py --dataset ./dataset_v3 --checkpoint ./modelos_v3/mejor_modelo.pt --onnx ./modelos_v3/spectral_sense.onnx
```

Reporta Pd vs SNR con Pfa fijada en validación, CNN contra detector de energía, el punto de operación de campo (p ≥ 0.20) y la latencia ONNX.

### 4. Analizar el historial de entrenamiento

```bash
MPLBACKEND=Agg python analizar_entrenamiento.py --historial ./modelos_v3/historial.json
```

### 5. Captura real con RTL-SDR (QA contra el RNF, formato v2 de legado)

> Esta cadena produce el formato v2 (2.4 MHz, PSD normalizada por percentiles) y no sirve para entrenar el modelo v3. Sigue siendo útil para caracterizar el entorno y cruzar la ocupación con el RNF. El dataset del v3 se captura con el bladeRF (Roadmap).

Caracterización/sanity-check del entorno RF (barrido de banda ancha + captura I/Q puntual), con parámetros ya elegidos para el NESDR SMArt v5 y la banda de 39 canales del proyecto (14-52, 470-704 MHz):

```bash
IA/herramientas/escanear_tvws.sh scan              # barrido completo de la banda, genera tabla por canal + gráfica
IA/herramientas/escanear_tvws.sh iq -c 24 -d 1      # captura I/Q de 1s centrada en el canal 24
```

Ver cabecera de `escanear_tvws.sh` para la justificación de cada parámetro por defecto (rango, bin, ganancia, recorte de bordes).

Para etiquetar esas capturas contra el RNF del MTC (fuente primaria de la etiqueta, el detector de energía sólo es cruce de QA):

```bash
python IA/herramientas/etiquetar_rnf.py --generar-plantilla-rnf rnf_mi_distrito.csv   # completar a mano desde rnf.mtc.gob.pe/Television
python IA/herramientas/etiquetar_rnf.py --capturas ~/tvws_capturas --rnf rnf_mi_distrito.csv \
    --qa ~/tvws_capturas/scan_..._canales.csv --salida ./dataset_real/etiquetado
```

Produce un `.npz` por captura en formato v2 de legado. Esto **no** arma train/val/test ni hace el split por sesión — eso sigue pendiente (`construir_dataset.py`, protocolo completo en `pipeline_dataset_v2.md`).

**Para recolectar en campo (varias zonas/sesiones de horario), usar la GUI en vez de los comandos de arriba a mano:**

```bash
~/envs/IA/bin/pip install -r IA/herramientas/requirements.txt   # requests, una sola vez (tkinter/matplotlib ya están disponibles)
~/envs/IA/bin/python3 IA/herramientas/recolector_app.py
```

Interfaz de escritorio tkinter (no web) que envuelve `escanear_tvws.sh`/`etiquetar_rnf.py`/`rnf_web.py` en pestañas: **Espectro** (barrido + distribución de energía en toda la banda, gráfico embebido con matplotlib), **RNF** (consulta en vivo a rnf.mtc.gob.pe para cualquier distrito de Lima provincia, o cargar un CSV ya guardado), **Captura + etiquetado** (captura los 39 canales y etiqueta en un solo paso, con barra de progreso y los mismos avisos de QA de `etiquetar_rnf.py`), **Inventario** (cuántas muestras hay por localidad/hora de sesión, contra los mínimos de `pipeline_dataset_v2.md`) y **Hardware** (detección del dispositivo, `rtl_test`). La barra de sesión (arriba de las pestañas) pide una hora exacta (HH:MM, no una categoría mañana/tarde/noche) para poder correlacionar después la ocupación con el horario real de la captura. Cada sesión etiquetada queda con un `_sesion.json` (zona, distrito, hora exacta, ganancia, LNA sí/no) para trazabilidad. Las operaciones largas (barrido, consulta RNF, captura de 39 canales) corren en un hilo de fondo para no congelar la ventana.

### 6. Inferencia en campo (uso en producción dentro del Gateway)

```python
import time
from inferencia import ChannelClassifier, SpectralOccupancyMap

clf  = ChannelClassifier("./modelos_v3/spectral_sense.onnx")
mapa = SpectralOccupancyMap()
piso = np.load("piso_rx2_ganancia_X.npy")    # (384,) medido con carga de 50 Ω

# VS1: LO en el centro del canal activo; VS2: LO en POSICIONES_VS2[k]["centro_mhz"]
r = clf.classify_captura(iq, f_centro_mhz=f_lo, piso_db=piso)
mapa.actualizar(r, timestamp=time.time(), fuente="VS1")
print(mapa.mapa_actual()["libres_por_indice"])
```

---

## Métricas del modelo

**Modelo v3 (07/12/2026)**, entrenado con 8 400 capturas sintéticas (`dataset_v3`, semilla 42, sin NTSC; early stopping en la época 48, mejor AUC de validación 0.9994) y evaluado sobre 1 800 capturas de test (4 507 canales que deciden, 1 758 ocupados). Cifras completas en `graficas_eval_v3/evaluacion.json`. Este doc es el canónico de estas cifras.

Probabilidad de detección de ISDB-Tb según el SNR de canal, con Pfa = 5 % fijada sobre los canales libres de validación:

| SNR (dB) | n | CNN | Energía, piso calibrado | Energía, piso estimado en la captura |
|---|---|---|---|---|
| −8 a −4 | 206 | **0.961** | 0.160 | 0.718 |
| −4 a 0 | 199 | **1.000** | 0.407 | 0.879 |
| 0 a 3 | 136 | 1.000 | 0.993 | 0.978 |
| 3 a 6 | 141 | 1.000 | 1.000 | 0.936 |
| ≥ 6 | 1 076 | 1.000 | 1.000 | 0.99–1.00 |
| **Global** | 1 758 | **0.995** (Pfa test 5.4 %) | 0.834 (5.5 %) | 0.945 (5.2 %) |

| Otra métrica | Resultado |
|---|---|
| AUC (CNN / energía calibrada / energía local) | 0.9992 / 0.9591 / 0.9715 |
| Punto de operación de campo (libre si p < 0.20) | Pd 0.990, Pfa 1.1 % (VS2 2.0 %, VS1 0.5 %) |
| Pd en el tramo −8 a −4 dB con p ≥ 0.20 | 0.913 |
| NTSC-M sintético sin haberlo visto en el entrenamiento (3 000 capturas aparte, 30 % NTSC) | 5.2 % declarado libre (19 % bajo 0 dB, 0 % desde 0 dB). El v2 declaraba libre el 100 % |
| Margen | MAE 0.19 dB; Spearman 0.33 entre canales libres (en el sintético casi todos están limpios, así que hay poco que ordenar) |
| Latencia ONNX Runtime (CPU, este portátil) | 0.21 ms media, 0.22 ms P99 |

**Lectura:**
- La CNN le gana a las dos líneas base justo donde importa, cerca del ruido. El detector calibrado pierde porque el ruido ambiente (0–3 dB en la mitad de las capturas) no está en la calibración: para no dar falsas alarmas tiene que subir el umbral. El detector con piso local corrige eso, pero falla cuando la captura entera está ocupada. La CNN usa la forma: los bordes de la meseta y el contraste con el resto de la captura.
- **Son datos sintéticos.** El ISDB-Tb simulado tiene bordes nítidos y el piso es plano salvo el filtro. En campo habrá interferencias angostas, recrecimiento de vecinos más irregular, desvanecimiento y un piso que cambia con la temperatura. Estas cifras validan el diseño (geometría, escala, agrupación, evaluación), no el desempeño en campo. La validación real necesita el dataset del bladeRF y el piso medido en banco.
- El modelo v2 (`modelos/`, AUC 1.0 sobre sub-bandas de 56 MHz con primarios ≥10 dB) no es comparable: medía una tarea más fácil y con un formato que ya no existe en campo.

El umbral operativo (`UMBRAL_LIBRE = 0.20`, no 0.5) está elegido para minimizar falsos negativos: declarar libre un canal con un primario activo es un error regulatorio grave, mientras que declarar ocupado un canal libre solo cuesta eficiencia espectral.

Para reproducir:

```bash
python generar_dataset_sintetico.py --n_muestras 12000 --salida ./dataset_v3
python entrenamiento.py --modo entrenar --dataset ./dataset_v3 --salida ./modelos_v3 --epocas 60
MPLBACKEND=Agg python evaluar_modelo.py --dataset ./dataset_v3
```

---

## Roadmap

- [x] Arquitectura del modelo definida y validada (backbone + cabeza dual ocupación/margen)
- [x] División en módulos: `nucleo.py` / `inferencia.py` / `entrenamiento.py`
- [x] Pipeline de entrenamiento con manejo correcto de etiquetas desconocidas (`BCEWithLogitsLossMasked`, `MargenLossMasked`)
- [x] Dataset sintético v2 (sub-banda de 56 MHz, con etiqueta de margen; reemplazado por el v3)
- [x] `SpectralOccupancyMap`: agregación de 5 sub-bandas en mapa de 39 canales con timestamp por canal (v2)
- [x] Eliminación de LoRa: inferencia usa OpenVINO/CPU, sin ninguna dependencia de transporte de control
- [x] Re-entrenamiento completo y medición de métricas con pooling posicional (corrige la atribución canal-logit que la cabeza dual original, con GlobalAveragePool, no garantizaba)
- [x] **Modelo v3 por la reformulación del 09/11/2026 (07/12/2026):** capturas de 18.432 MHz (VS1/VS2, 19 posiciones, canales 14-51), Welch sobre toda la captura, dB sobre piso calibrado, salida por tramos con agrupación por máscara, margen medible, generador I/Q (corrige el ruido y la fuga de `claudedocs/espectro_tv_digital_peru.md` §8.3), evaluación Pd vs SNR contra detector de energía, `SpectralOccupancyMap` con fuente y evidencia parcial
- [ ] Medir en banco el piso de RX2 con carga de 50 Ω por ganancia, la banda útil real (supuesto ±8.6 MHz) y la fuga DC (Prueba 4a-0); ajustar `MEDIA_BANDA_UTIL_MHZ` y el generador
- [ ] Captura del dataset real v3 con el bladeRF: adaptar `recolector_app.py` (18.432 MSPS, ganancia fija, guardar `psd_rel_db` y algunos `.iq`), etiquetar por canal contra el RNF
- [ ] Detección por prefijo cíclico para bajar del límite del detector de energía (`claudedocs/espectro_tv_digital_peru.md` §7.4)
- [ ] Dataset real en el formato nuevo: capturarlo con el bladeRF a 18.432 MSPS. El RTL-SDR (2.4 MHz) sigue sirviendo para el QA de ocupación y el etiquetado contra el RNF, pero no produce este formato.
- [ ] Captura de dataset real con RTL-SDR V4 en Lima (Fase 1; solo QA de ocupación desde el v3)
- [ ] Re-entrenamiento y validación con dataset real
- [ ] Integración con `CognitiveEngine` (Fase 2) — política de selección, canal refugio, control in-band
- [ ] Despliegue e inferencia en el Gateway (OptiWork SFF 3050)
- [ ] Pruebas de campo en enlace piloto urbano (Fase 3)

### Ideas de IA adicionales (propuestas 09/11/2026, revisadas 07/12/2026)

Propuestas, no decididas. Regla común: cada idea se compara contra una
línea base simple (regla fija, PI, tabla) y solo se adopta si le gana.
Contexto del hardware: `SPECS EQUIPOS/SDR_ENLACE`, §"Restricciones de
arquitectura"; ventanas de silencio: `claudedocs/arquitectura_enlace_datos.md` §2.5.

**Prioritarias** (en este orden: 1-2 junto con el rediseño, 3-4 con el dataset nuevo, 5 con el enlace activo)

- [ ] **1. Detector de "señal desconocida" (fuera de distribución).** Un autoencoder sobre el PSD marca como ocupado lo que no reconoce. Prueba inmediata: entrenar sin NTSC y medir si detecta las muestras de `--prob_ntsc` (hoy el modelo declara libre el 100 % del NTSC sintético).
- [ ] **2. Filtro temporal + umbral calibrado.** HMM o GRU pequeña que acumula evidencia entre capturas, y calibración conforme para reemplazar `UMBRAL_LIBRE = 0.20` por un umbral con garantía sobre los falsos negativos. Calibrar por sitio (la garantía se rompe si cambia el entorno).
- [ ] **3. Detector de primario en el canal activo sin silenciar el enlace.** Red pequeña sobre error en pilotos, EVM por subportadora y potencia en las guardas TDD. VS1 ya cubre lo básico; esto detectaría entre ventanas y permitiría espaciarlas (hoy ~2.9 % del tiempo). Simular primero con la cadena de la Prueba 13 mezclando ISDB-Tb.
- [ ] **4. Etiquetado débil.** Combinar RNF, energía y correlación de prefijo cíclico para estimar la etiqueta real (p. ej. los canales autorizados sin energía de Los Olivos). Necesario para el dataset de 18.432 MHz.
- [ ] **5. Control de potencia + modulación conjuntos.** Línea base: la regla por SNR ya especificada (`claudedocs/arquitectura_enlace_datos.md` §4.1) o un PI; un bandit con límites seguros solo si les gana.

**Ganaron peso con la reformulación**

- [ ] **Planificador de sensado:** qué canales mirar en cada VS2, ahora que el tiempo de sensado es escaso.
- [ ] **Sensado cooperativo:** el Cliente mide su canal activo con RX1 durante VS1 y lo reporta; fusión simple con el mapa del Gateway. Sin hardware nuevo.
- [ ] **Predistorsión del PA:** la interfaz ×3 deja espacio para el recrecimiento espectral. Probar antes un polinomio con memoria; requiere ruta de realimentación.

**Segunda línea**

- [ ] Selección de canal con bandit (Thompson/UCB), dentro de los canales autorizados y explorando poco.
- [ ] Ordenar el Top 4 por probabilidad de seguir libre.
- [ ] Ocupación por hora: empezar con una tabla bayesiana por canal y hora.
- [ ] Clasificador de tipo de señal (ISDB-Tb / NTSC / otro) como cabeza extra.
- [ ] Diagnóstico remoto de caídas (primario, PA, USB, antena) con detección de anomalías.
- [ ] Gemelo digital aprendido del PA y el canal, para entrenar las ideas de decisión sin gastar enlace.
- [ ] Mapa radioeléctrico (kriging + residuos) como prototipo de base de datos; no sustituye a una autorizada.
- [ ] RAG sobre la normativa y extracción con LLM de los planes de canales del MTC (revisión legal sigue siendo humana).
- [ ] Preentrenamiento autosupervisado y aprendizaje activo en `recolector_app.py`.

**Descartadas:** receptores neuronales (DeepRx, ViterbiNet; sobra margen de enlace), reducción de PAPR con autoencoder, huellas RF, TDD dinámico (el 50/50 está cerrado) y predicción de desvanecimiento (con ~3 h de enlace no hay datos).

---

## Proyecto

**Diseño y Validación de un prototipo de Radio Cognitiva basado en Hardware SDR asimétrico y Deep Learning para el acceso dinámico a TVWS en zonas rurales**
Universidad Nacional de Ingeniería · Facultad de Ingeniería Eléctrica y Electrónica (IITMC)
Grupo de Investigación VRI 2024–2026 · Mayo–Diciembre 2026

PI: Galvez Legua, Mauricio Pedro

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

> **Modelo v3 (07/12/2026).** RX1 y RX2 del bladeRF comparten oscilador
> local y tasa de muestreo (`SPECS EQUIPOS/SDR_ENLACE`, §"Restricciones de
> arquitectura"), así que el sensado se hace en ventanas de silencio del TDD
> con capturas de 18.432 MHz (`claudedocs/arquitectura_enlace_datos.md`
> §2.5). El modelo v2 (barrido de 5 sub-bandas de 56 MHz, inviable en campo)
> queda solo en el historial de git.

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

`estado`: `libre` (p < umbral de la geometría del LO, hoy 0.20), `ocupado`, `sospechoso` (p ≥ 0.65 → VS1 extra para confirmar) o `emergencia` (p ≥ 0.95 → salto inmediato), para el disparador D1 del `CognitiveEngine`.

### Mapa (`SpectralOccupancyMap.mapa_actual`)

```python
{
    "canales": {30: {"prob_ocupado": 0.02, "margen_db": -0.1, "libre": True, "estado": "libre",
                     "antiguedad_ms": 140.0, "fuente": "VS1", "confirmado_vs1": True,
                     "antiguedad_confirmacion_ms": 140.0}, ...},   # 14-51
    "libres_por_indice": [30, ...],     # solo confirmados con VS1; SIN preordenar por política
    "pendientes_vs1":    [22, ...],     # libres según VS2, esperan una VS1 (estado "pendiente_vs1")
    "sin_lectura":       [14, 15, ...], # nunca sensados en forma completa
    "evidencia_parcial": {29: {"prob_ocupado": 0.10, "antiguedad_ms": 900.0}},
    "requerir_confirmacion_vs1": True,
}
```

**Confirmación con VS1 (09/12/2026)**: un canal que solo VS2 vio libre no se libera; queda `pendiente_vs1` hasta que una captura con geometría VS1 que lo vea completo (fracción ≥ 0.9, lo que incluye a los vecinos ±6 MHz del canal central) lo declare libre. Cualquier lectura completa "ocupado" revoca la confirmación; vence a los `EDAD_MAX_CONFIRMACION_VS1_S` = 30 s (provisional, período del nivel 3; revisar cuando se mida T_retune). Una captura marcada VS1 cuyo LO no es de geometría VS1 no confirma (avisa), y una lectura con timestamp anterior a la última del canal se ignora. `mapa.cola_confirmacion_vs1()` devuelve los canales a confirmar (por margen, luego p, luego antigüedad) para que el `CognitiveEngine` programe esas capturas. `SpectralOccupancyMap(requerir_confirmacion_vs1=False)` vuelve al comportamiento anterior, salvo que en ambos modos una lectura con timestamp anterior a la última del canal se ignora. Por definición la VS1 mira solo el canal activo: confirmar otro canal necesita una ventana re-sintonizada de duración VS1 (≈ 2·T_retune + 4.17 ms, estimación) que todavía no está en la tabla de `claudedocs/arquitectura_enlace_datos.md` §2.5. Autoverificación: `python herramientas/verificar_mapa_vs1.py`.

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
├── protocolo_dataset_real.md      # protocolo de campo del dataset real: ubicaciones, horarios, etiquetado, split por sesión, metas
│
├── nucleo.py                      # constantes, geometría de captura, PSD, modelo por tramos, agrupación, pérdidas (+ legado v2)
├── inferencia.py                  # ChannelClassifier (ONNX, una captura de 18.432 MHz) + SpectralOccupancyMap
├── entrenamiento.py               # TVWSDataset v3, entrenamiento, ajuste fino (--modo ajustar), exportación ONNX (CLI)
├── generar_dataset_sintetico.py   # generador sintético v3 a nivel I/Q (VS1/VS2, ISDB-Tb, NTSC opcional)
├── evaluar_modelo.py              # evaluación: Pd vs SNR, CNN vs detector de energía, latencia
├── construir_dataset.py           # sesiones bladeRF etiquetadas -> dataset v3 real (split por sesión, metadata.json)
├── recalibrar_umbral.py           # PROPONE UMBRAL_LIBRE_POR_GEOMETRIA desde la validación real (cota de Clopper-Pearson); no lo aplica
├── analizar_entrenamiento.py      # gráficas de loss/AUC/F1 desde historial.json
│
├── herramientas/
│   ├── escanear_tvws.sh           # barrido ancho (rtl_power) + captura I/Q puntual (rtl_sdr) con el NESDR SMArt v5
│   ├── analizar_barrido.py        # mapea un barrido a los 39 canales del proyecto (14-52), QA de ocupación
│   ├── etiquetar_rnf.py           # etiqueta contra el RNF: sesiones bladeRF (--sesion-bladerf -> etiquetas.csv) o .iq RTL-SDR (v2, solo QA)
│   ├── rnf_web.py                 # consulta en vivo al RNF (rnf.mtc.gob.pe) para distritos de Lima provincia
│   ├── recolector_app.py          # GUI (tkinter) de campo: modo bladeRF (dataset v3) o RTL-SDR (QA v2)
│   ├── recolector_bladerf.py      # lógica sin GUI del recolector bladeRF (plan de barrido, backends, sesión, inventario)
│   ├── formato_bladerf.py         # formato de sesión: SC16 Q11, sesion.json/capturas.csv, pisos, script de bladeRF-cli
│   ├── calibrar_piso.py           # piso de RX2 con carga de 50 Ω por ganancia + banda útil + ancho de la fuga DC
│   ├── simular_sesion_bladerf.py  # sesiones y cargas de 50 Ω simuladas con el formato real (pruebas sin hardware)
│   ├── prueba_e2e_simulada.py     # prueba de punta a punta del pipeline real con datos simulados (--rapido ~30 s)
│   ├── verificar_mapa_vs1.py      # autoverificación de la confirmación con VS1 del mapa
│   └── requirements.txt           # requests -- instalar en el mismo entorno que nucleo.py
│
├── dataset_real/                  # legado v2 (RTL-SDR, Los Olivos) + CSVs de RNF consultados; las sesiones bladeRF van a ~/tvws_capturas/bladerf
├── modelos_v3/                    # checkpoint, ONNX e historial del modelo v3 (referencia)
├── modelos_v3b/                   # candidato v3b (NTSC + refuerzo de vecinos), sin promover
├── dataset_v3b/                   # (generado) dataset sintético del candidato v3b
├── graficas_eval_v3b/             # evaluaciones v3 vs v3b y diagnostico_vs2/
├── modelos_v3b_s1..s6/            # (generado) receta v3b con 6 semillas y criterio de seguridad; s6 = candidato
├── modelos_v3b_ens/               # (generado) ensamble de s1..s6 (media de probabilidades por tramo), sin promover
├── graficas_eval_v3c/             # tabla por semilla (val), umbrales propuestos, test de s6, ensamble y conf_vs1/
├── dataset_v3/                    # (generado) dataset sintético v3, regenerable con semilla 42
└── graficas_eval_v3/              # evaluacion.json y pd_vs_snr.png
```

`IA/herramientas/recolector_app.py` es la interfaz de campo recomendada: en modo bladeRF captura y etiqueta sesiones del dataset v3 (uso rápido §5), en modo RTL-SDR sigue siendo la herramienta de QA v2 (§6). `construir_dataset.py` arma train/val/test por sesión a partir de las sesiones bladeRF etiquetadas.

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

En Linux, para captura con RTL-SDR (QA v2, §6):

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

# Candidato v3b (09/12/2026): NTSC + hombros fuera de canal + refuerzo de "débil junto a vecino fuerte"
python generar_dataset_sintetico.py --n_muestras 12000 --semilla 42 --prob_ntsc 0.25 --ntsc_fuera_canal \
    --refuerzo_vecinos_vs2 0.3 --refuerzo_vecinos_vs1 0.1 --salida ./dataset_v3b
```

- `--ntsc_fuera_canal`: un NTSC deja hombros en sus canales vecinos (nivel y caída supuestos, como los del ISDB-Tb). Un vecino sin primario sigue etiquetado libre y su `margen_db` refleja esa potencia.
- `--refuerzo_vecinos_vs2/_vs1 P`: con probabilidad P por captura, un canal que decide queda débil (−8 a −3 dB) o libre, 50/50, y cada adyacente queda ocupado y fuerte con probabilidad 0.8. Son los casos donde se escapa VS2 (§Métricas).
- Con las opciones nuevas apagadas el generador reproduce `dataset_v3` bit a bit; los `.npz` reforzados traen además `refuerzo`.

Cada `.npz` guarda `psd_rel_db` (384 puntos, dB sobre el piso), `geometria` (0 VS2, 1 VS1), y por slot `offsets`, `etiquetas`, `margen_db`, `snr_db`, `fraccion` y `tipo_senal` (-1 sin slot, 0 libre, 1 ISDB-Tb, 2 NTSC-M).

### 2. Entrenar

```bash
python entrenamiento.py --modo entrenar --dataset ./dataset_v3 --salida ./modelos_v3 --epocas 60
```

```bash
# Con semilla y checkpoint elegido por seguridad (peor Pfa entre VS2 y VS1 al umbral que cumple CP95 ≤ 1 % en val)
python entrenamiento.py --modo entrenar --dataset ./dataset_v3b --salida ./modelos_v3b_s6 --epocas 60 \
    --paciencia 20 --semilla 6 --criterio_seleccion seguridad --hilos 3
```

```bash
# Ensamble de checkpoints en un solo .pt/ONNX (misma entrada y salida que un modelo; evaluar_modelo.py y recalibrar_umbral.py lo cargan igual)
python entrenamiento.py --modo ensamblar --miembros ./modelos_v3b_s{1..6}/mejor_modelo.pt --regla probs --salida ./modelos_v3b_ens
```

Por defecto `--criterio_seleccion auc`, sin semilla, igual que antes. Con la misma semilla y el mismo número de hilos en CPU el resultado es idéntico. Exporta automáticamente a ONNX al finalizar. `--modo test` es el smoke test (modelo sin entrenar, export ONNX y una captura sintética de punta a punta).

### 3. Evaluar

```bash
MPLBACKEND=Agg python evaluar_modelo.py --dataset ./dataset_v3 --checkpoint ./modelos_v3/mejor_modelo.pt --onnx ./modelos_v3/spectral_sense.onnx
```

Reporta Pd vs SNR con Pfa fijada en validación, CNN contra detector de energía, el punto de operación de campo (umbral libre por geometría, hoy 0.20) y la latencia ONNX.

### 4. Analizar el historial de entrenamiento

```bash
MPLBACKEND=Agg python analizar_entrenamiento.py --historial ./modelos_v3/historial.json
```

### 5. Dataset real v3 con el bladeRF (listo en software, sin probar en hardware)

Cadena completa: calibrar el piso → capturar sesiones → etiquetar contra el RNF → construir el dataset. Probada de punta a punta solo con sesiones simuladas (`simular_sesion_bladerf.py` y `--backend simulado`). **Sin verificar en hardware:** la sintaxis de los comandos `set ... rx2` de `bladeRF-cli`, que `rx config format=bin channel=2` escriba un solo canal I,Q, y si el descarte inicial de 8192 muestras alcanza tras `rx start` y cada re-sintonía. Todo eso está concentrado en `formato_bladerf.generar_script_bladerf` (con `--dry-run` imprime el script).

**Formato de sesión** (una carpeta por sesión, se guarda todo el I/Q):

```
sesiones_bladerf/<fecha>_<zona>_<HHMM>/
  sesion.json          zona, distrito, fecha, hora HH:MM, serie, canal RX2, ganancia fija, AGC off,
                       fs 18.432 MSPS, BW RF (18 MHz por defecto), LNA, bias-tee, descarte_muestras, piso (ruta + sha256), parcial
  rnf.csv              copia del RNF consultado ese día
  capturas.csv         archivo, geometría (VS1/VS2), f_lo_hz, n_muestras, timestamp, repetición
  iq/*.sc16            SC16 Q11: int16 little-endian intercalado I,Q, sin cabecera (formato de bladeRF-cli/libbladeRF)
  etiquetas.csv        (etiquetar_rnf) una fila por captura × slot: etiqueta RNF, energía, snr_est_db, qa, etiqueta_revisada
  etiquetas_meta.json  sha256 del rnf.csv, del piso y de las columnas no editables con que se etiquetó
```

Solo se aceptan las geometrías del modelo: LO en una de las 19 `POSICIONES_VS2` con 18 432 muestras, o en el centro de un canal 14-51 con 76 800 (VS1). La revisión manual va en la columna `etiqueta_revisada` (regla en `protocolo_dataset_real.md` §2). Editar otra columna, o el `rnf.csv` o el piso después de etiquetar, hace fallar `construir_dataset.py`.

```bash
cd IA
# 1. Piso por ganancia con carga de 50 Ω en lugar de la antena (si en campo hay LNA, la carga va en su entrada)
python herramientas/calibrar_piso.py capturar --serie <serie> --ganancias 30 40 \
    --salida ~/tvws_capturas/bladerf/cargas_50ohm --procesar --pisos ~/tvws_capturas/bladerf/pisos
# 2. Sesiones: GUI de campo (modo bladeRF: barrido de las 19 VS2 + VS1, N repeticiones, etiqueta al terminar)
~/envs/IA/bin/python herramientas/recolector_app.py --equipo bladerf
#    re-etiquetar a mano una sesión: python herramientas/etiquetar_rnf.py --sesion-bladerf <dir_sesion>
# 3. Dataset (split por sesión, protocolo §3; --test_sesiones fija el test)
python construir_dataset.py ~/tvws_capturas/bladerf/sesiones_bladerf/* --salida ./dataset_real_v3

# Sin hardware: mismas herramientas con datos simulados
python herramientas/simular_sesion_bladerf.py lote --salida /tmp/sim --zonas UNI-Rimac Cieneguilla --horas 07:30 13:00 20:30
python herramientas/etiquetar_rnf.py --sesion-bladerf /tmp/sim/sesiones_bladerf/*
~/envs/IA/bin/python herramientas/recolector_app.py --backend simulado --dir-bladerf /tmp/sim_gui
```

**El piso** es la media lineal de `nucleo.iq_a_psd_rel_db(iq, 0)` sobre las capturas de carga: el mismo preprocesamiento que la inferencia y la misma convención que el generador sintético. `calibrar_piso.py` **no escribe el piso** si hay muestras saturadas o si la deriva de nivel entre capturas o entre LO supera 1 dB (4 × el error de calibración de ±0.25 dB que asume el generador); `--forzar` lo escribe marcado y el recolector no lo ofrece. Un piso existente no se sobrescribe, porque las sesiones guardan su sha256. Además reporta, **sin tocar `nucleo.py`**:
- **Banda útil:** la caída del piso en ±8.6 MHz y el borde de −3 dB, contra los rangos que produce el filtro del generador (caída 4.4-11.6 dB, borde ±8.08-8.50 MHz). Avisa si cualquiera sale de rango; en simulación avisa siempre con un filtro que empieza a caer en 7.0 u 8.9 MHz y nunca con el del modelo. Zona gris, medida en simulación sobre 1000 equipos (no es una constante del código): un filtro que empieza a caer en 7.4-7.5 MHz (el modelo usa 7.6-8.0) avisa en ≤20 % de los casos.
- **Fuga DC:** ancho con FFT de 4096 puntos sin `corregir_dc_offset`, contra `MEDIA_ZONA_DC_MHZ` y la máscara de ±3 bins. En simulación esa máscara deja residuo desde ~±100 kHz de fuga, menos de lo que sugieren sus ±168 kHz nominales; si el banco mide una fuga más ancha hay que ensancharla y reentrenar.

Con 50 Ω se mide la forma del ruido, no la respuesta del filtro a una señal. El modo `tono` (generador de señales externo) queda como TODO.

Cada `.npz` real guarda también `qa` y `revisada` por slot (los usan `--modo ajustar` y `recalibrar_umbral.py`; `TVWSDataset` no los lee).

**Ajuste sobre datos reales y umbral** (preparado; sin datos reales todavía no se ejecuta):

```bash
cd IA
# Ajuste fino desde el v3 sintético, mezclando sintético para no perder la cabeza de margen
python entrenamiento.py --modo ajustar --checkpoint ./modelos_v3/mejor_modelo.pt --dataset_real ./dataset_real_v3 \
    --mezcla_sintetico ./dataset_v3 --frac_sintetico 0.5 --salida ./modelos_v3_real
# Propuesta de umbral sobre la validación real (test solo con --permitir_test)
python recalibrar_umbral.py --dataset ./dataset_real_v3 --onnx ./modelos_v3_real/spectral_sense.onnx --salida ./umbral_real
# Todo el flujo con datos simulados, para re-probar cuando cambie el código (salida fuera del repo)
python herramientas/prueba_e2e_simulada.py --salida /tmp/e2e --rapido --limpiar
```

- **`--modo ajustar`:** lr por defecto 1e-4 (1/10 de entrenar), `--congelar N` bloques iniciales opcional. La época se elige sobre la **validación real**, no la sintética: menor Pfa en el umbral más alto con ≤1 % de ocupados declarados libres (`--fnr_objetivo`), desempate por ocupados libres con 0.20 y luego por pérdida. Excluye de la selección los slots con `qa != ok` sin revisar (`--val_incluir_qa` los incluye). La época 0 es el modelo base: si ninguna lo mejora, se guarda el base. Escribe `mejor_modelo.pt`, `historial.json`, `spectral_sense.onnx` y `ajuste_origen.json` (checkpoint base y hashes de los datasets). Nunca escribe en la carpeta del checkpoint base. Las etiquetas de entrenamiento con `qa != ok` se usan tal cual salvo que el dataset se construya con `--excluir_qa`.
- **`recalibrar_umbral.py`:** por VS1, VS2 y global, el mayor umbral cuya cota superior de Clopper-Pearson (95 %) de ocupados declarados libres queda ≤1 %. Con 0 errores eso exige **≥299 ocupados que decidan por ámbito**; con menos, lo dice y no propone nada. Excluye `qa != ok` sin revisar por defecto y reporta también el resultado incluyéndolos. `--unidad canal_sesion` cuenta cada canal de cada sesión una sola vez (más conservador, porque los slots de un mismo canal en una sesión están correlacionados); la unidad principal queda por decidir. Imprime qué entrada de `nucleo.UMBRAL_LIBRE_POR_GEOMETRIA` habría que cambiar; **cambiarla es decisión humana.**
- Sobre la validación **sintética** de `dataset_v3` (n = 1 782 ocupados), 0.20 cumple el objetivo en global (cota 0.0088) y en VS1, pero **no en VS2** (4/674, cota 0.0135); el umbral que lo cumpliría en VS2 sería 0.02. Es solo sintético, pero anticipa que con datos reales puede hacer falta un umbral por geometría.

**Evaluación sobre datos reales:** las capturas reales no traen SNR, así que `etiquetar_rnf.py` calcula `snr_est_db` desde la energía sobre el piso (`nucleo.snr_estimado_db`), `construir_dataset.py` lo copia a los `.npz` y `evaluar_modelo.py` lo usa marcándolo `snr_fuente: "estimado"`, con tramos abiertos < −8 dB y ≥ 51 dB para que ningún ocupado (p. ej. autorizado por el RNF sin energía visible) quede fuera del Pd vs SNR.

### 6. Captura real con RTL-SDR (QA contra el RNF, formato v2 de legado)

> Esta cadena produce el formato v2 (2.4 MHz, PSD normalizada por percentiles) y no sirve para entrenar el modelo v3. Sigue siendo útil para caracterizar el entorno y cruzar la ocupación con el RNF. El dataset del v3 se captura con el bladeRF (§5).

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

Produce un `.npz` por captura en formato v2 de legado, solo para QA: `construir_dataset.py` trabaja únicamente con sesiones bladeRF (§5).

**Para recolectar en campo (varias zonas/sesiones de horario), usar la GUI en vez de los comandos de arriba a mano:**

```bash
~/envs/IA/bin/pip install -r IA/herramientas/requirements.txt   # requests, una sola vez (tkinter/matplotlib ya están disponibles)
~/envs/IA/bin/python3 IA/herramientas/recolector_app.py --equipo rtl   # sin flag abre en modo bladeRF
```

Interfaz de escritorio tkinter (no web) que envuelve `escanear_tvws.sh`/`etiquetar_rnf.py`/`rnf_web.py` en pestañas: **Espectro** (barrido + distribución de energía en toda la banda, gráfico embebido con matplotlib), **RNF** (consulta en vivo a rnf.mtc.gob.pe para cualquier distrito de Lima provincia, o cargar un CSV ya guardado), **Captura + etiquetado** (captura los 39 canales y etiqueta en un solo paso, con barra de progreso y los mismos avisos de QA de `etiquetar_rnf.py`), **Inventario** (cuántas muestras hay por localidad/hora de sesión, contra los mínimos de `protocolo_dataset_real.md`) y **Hardware** (detección del dispositivo, `rtl_test`). La barra de sesión (arriba de las pestañas) pide una hora exacta (HH:MM, no una categoría mañana/tarde/noche) para poder correlacionar después la ocupación con el horario real de la captura. Cada sesión etiquetada queda con un `_sesion.json` (zona, distrito, hora exacta, ganancia, LNA sí/no) para trazabilidad. Las operaciones largas (barrido, consulta RNF, captura de 39 canales) corren en un hilo de fondo para no congelar la ventana.

### 7. Inferencia en campo (uso en producción dentro del Gateway)

```python
import time
import numpy as np
from inferencia import ChannelClassifier, SpectralOccupancyMap

clf  = ChannelClassifier("./modelos_v3/spectral_sense.onnx")
mapa = SpectralOccupancyMap()
piso = np.load("piso_rx2_ganancia_X.npy")    # (384,) medido con carga de 50 Ω

# VS1: LO en el centro del canal activo; VS2: LO en POSICIONES_VS2[k]["centro_mhz"]
r = clf.classify_captura(iq, f_centro_mhz=f_lo, piso_db=piso)
mapa.actualizar(r, timestamp=time.time(), fuente="VS1")   # fuente fija la geometría del umbral: que coincida con el LO
print(mapa.mapa_actual()["libres_por_indice"])   # una VS2 sola no libera: sus libres van a "pendientes_vs1"
print(mapa.cola_confirmacion_vs1())               # canales que esperan una captura VS1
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
| NTSC-M sintético sin haberlo visto en el entrenamiento (set aparte de 3 000 capturas con 30 % NTSC, semilla 7; los 134 NTSC de su split test) | 5.2 % declarado libre (19 % bajo 0 dB, 0 % desde 0 dB). Depende de la corrida: el mismo modelo reentrenado da 1.5 %. El v2 declaraba libre el 100 % |
| Margen | MAE 0.19 dB; Spearman 0.33 entre canales libres (en el sintético casi todos están limpios, así que hay poco que ordenar) |
| Latencia ONNX Runtime (CPU, este portátil) | 0.21 ms media, 0.22 ms P99 |

**Lectura:**
- La CNN le gana a las dos líneas base justo donde importa, cerca del ruido. El detector calibrado pierde porque el ruido ambiente (0–3 dB en la mitad de las capturas) no está en la calibración: para no dar falsas alarmas tiene que subir el umbral. El detector con piso local corrige eso, pero falla cuando la captura entera está ocupada. La CNN usa la forma: los bordes de la meseta y el contraste con el resto de la captura.
- **Son datos sintéticos.** El ISDB-Tb simulado tiene bordes nítidos y el piso es plano salvo el filtro. En campo habrá interferencias angostas, recrecimiento de vecinos más irregular, desvanecimiento y un piso que cambia con la temperatura. Estas cifras validan el diseño (geometría, escala, agrupación, evaluación), no el desempeño en campo. La validación real necesita el dataset del bladeRF y el piso medido en banco.
- El modelo v2 (AUC 1.0 sobre sub-bandas de 56 MHz con primarios ≥10 dB) no es comparable: medía una tarea más fácil y con un formato que ya no existe en campo.

El umbral operativo (`UMBRAL_LIBRE = 0.20`, no 0.5) está elegido para minimizar falsos negativos: declarar libre un canal con un primario activo es un error regulatorio grave, mientras que declarar ocupado un canal libre solo cuesta eficiencia espectral. Desde el 09/12/2026 la inferencia usa `UMBRAL_LIBRE_POR_GEOMETRIA` (VS1 y VS2, hoy ambos 0.20; un LO que no es VS1 ni VS2 usa el más bajo y emite un aviso), y `evaluar_modelo.py --umbral_vs2/--umbral_vs1` evalúa otros valores sin tocar `nucleo.py`.

### VS2 y TV analógica (diagnóstico del 09/12/2026)

**El 0.20 no cumple el objetivo en VS2.** El objetivo es una cota superior de Clopper-Pearson (95 %) de ocupados declarados libres ≤ 1 % (`recalibrar_umbral.py`). Con el v3:

| Conjunto | VS2 con 0.20 | Cota | VS1 con 0.20 | Cota |
|---|---|---|---|---|
| val de `dataset_v3` | 4/674 | 0.0135 | 5/1108 | 0.0095 |
| test de `dataset_v3` | 13/708 | 0.029 | 5/1050 | 0.010 |

Cumplir en VS2 con la val exigiría bajar su umbral a ~0.02, con Pfa en VS2 de ~4 %. Detalle en `graficas_eval_v3b/diagnostico_vs2/`.

**Por qué se escapan** (17 escapes VS2 en val+test; `diagnostico_vs2/diag.txt` y `contrafactual_v3.json`):
- Todos tienen SNR < −4 dB; desde −4 dB no hay ninguno en ninguna geometría.
- Factor de riesgo principal: un canal adyacente ocupado (16/17; 11/17 con uno fuerte, ≥ 20 dB). Sus hombros entran en el canal y una señal débil se parece a un canal libre con hombro. En contrafactuales pareados, con vecinos fuertes el escape en VS2 sube a 21-39 % y con vecinos libres baja a ~1 %.
- Lo agravan el ruido ambiente sin calibrar (con 3 dB los escapes se duplican) y la captura de 1 ms: una VS2 de 4.17 ms los reduce entre un tercio y la mitad, pero eso es una decisión del framing TDD.
- No se atribuye a la agregación log-mean-exp: con 0.20 fijo, tomar el máximo de los tramos escapa menos (1.5-1.75 % contra 4.75-6 %), pero a costa de más falsas alarmas, y no hay una comparación a Pfa igualada guardada. La fuga DC no influyó, pero solo porque la sintética no tiene ancho; una fuga real queda por medir (Prueba 4a-0).

**Candidato v3b** (`dataset_v3b`, comando en uso rápido §1; `modelos_v3b`, 60 épocas, mejor en la 54; evaluaciones en `graficas_eval_v3b/`). **No reemplaza a `modelos_v3`**, que sigue siendo el modelo de referencia de esta sección.

| | v3 | v3b | v3 reentrenado (otra corrida) |
|---|---|---|---|
| Pd ISDB −8 a −4 dB, Pfa 5 %, test de `dataset_v3` | 0.961 | 0.966 | 0.971 |
| VS2 con 0.20, val de `dataset_v3` | 4/674 | 14/674 | 9/674 |
| VS2 con 0.20, test de `dataset_v3` | 13/708 | 10/708 | 13/708 |
| VS2 con 0.20, test de `dataset_v3b` | 60/865 | 19/865 | 45/865 |
| NTSC declarado libre, test de `dataset_v3b` | 9.0 % | 0 % | 5.8 % |

- **NTSC:** v3b no declara libre ningún NTSC, pero eso ya es dentro de distribución (se entrenó con 25 % de NTSC). Una ablación solo con NTSC, sin refuerzo, también da 0 %: la mejora viene de incluirlo.
- **VS2:** v3b escapa mucho menos en los casos de vecino fuerte (`dataset_v3b`), pero sobre la distribución de `dataset_v3` **no hay mejora demostrada**. Con la misma receta, otra corrida cambia mucho los escapes VS2 sobre 674 (v3: 4 y 9; v3b: 14 y 7), tanto como la diferencia entre recetas, porque el checkpoint se elige por AUC y no por la cola que importa.

**Varias semillas con criterio de seguridad (09/12/2026)**: receta v3b con semillas 1-6 y `--criterio_seleccion seguridad`. La semilla se eligió solo con val (peor Pfa al umbral CP entre las cuatro celdas val v3/v3b × VS2/VS1): gana s6. Umbrales propuestos = mínimo de las dos val: VS2 0.0153, VS1 0.0179. Test, evaluado una sola vez:

| s6 con 0.0153 / 0.0179 | test `dataset_v3` | test `dataset_v3b` |
|---|---|---|
| Ocupados declarados libres VS2 (cota CP95) | 2/708 (0.0089) | 1/865 (0.0055) |
| Ocupados declarados libres VS1 (cota CP95) | 4/1050 (0.0087) | 1/1129 (0.0042) |
| Pfa VS2 / VS1 | 0.110 / 0.032 | 0.179 / 0.042 |
| Pd a Pfa 5 % (CNN) | 0.996 | 0.993 |
| NTSC declarado libre | — | 0/486 |

- Cumple la cota de 1 % en las dos geometrías, pero en VS2 a costa de 11-18 % de Pfa. Ninguna semilla baja de ~10 % de Pfa en la val VS2 de `dataset_v3`: el límite es separar ocupados VS2 a SNR < −4 dB con vecino ocupado (1 ms) de los libres, no el tamaño de muestra.
- La dispersión entre semillas sigue siendo grande (peor Pfa CP en val v3b 0.068-0.115). La comparación con la época de máximo AUC (0.100 ± 0.025 contra 0.087 ± 0.020) es dentro de val y no demuestra mejor generalización.
- Umbrales tan bajos (~0.015) son sensibles a la calibración del piso, y modelo y umbrales se eligieron con las mismas val. Calibrados sobre sintético: hay que recalibrarlos con datos reales.
- **Sin promover**: `nucleo.py` sigue en 0.20/0.20 y `modelos_v3` es la referencia. Promover s6 con esos umbrales es decisión humana.

**Ensamble de las 6 semillas (09/12/2026, `modelos_v3b_ens`)**: los 6 miembros fijados de antemano, combinados por tramo antes de `agrupar_por_canal`. En val, la media de probabilidades (peor Pfa CP 0.09) gana a la media de logits (0.16-0.21: una semilla muy segura de "libre" arrastra la media). Umbrales propuestos en val: VS2 0.0163, VS1 0.0412. Test, una sola vez, frente a s6:

| | s6 (0.0153 / 0.0179) | ensamble (0.0163 / 0.0412) |
|---|---|---|
| `dataset_v3`: libres VS2 / VS1 (cota CP95) | 2/708 (0.0089) / 4/1050 (0.0087) | 2/708 (0.0089) / **6/1050 (0.0112), no cumple** |
| `dataset_v3`: Pfa VS2 / VS1 | 0.110 / 0.032 | 0.105 / 0.017 |
| `dataset_v3b`: libres VS2 / VS1 (cota CP95) | 1/865 (0.0055) / 1/1129 (0.0042) | 0/865 (0.0035) / 3/1129 (0.0069) |
| `dataset_v3b`: Pfa VS2 / VS1 | 0.179 / 0.042 | 0.163 / 0.023 |
| Pd ISDB [−8,−4) dB a Pfa 5 % (v3 / v3b) | 0.966 / 0.941 | 0.981 / 0.975 |
| Latencia ONNX CPU (laptop) | 0.19 ms | 1.1-1.3 ms |

- El ensamble mejora la Pd débil, la Pfa de VS1 y el margen, pero **la Pfa de VS2 baja solo 0.5-1.6 puntos**, y el umbral VS1 sacado de val no se sostuvo en el test de `dataset_v3`. Con ~1000 ocupados por celda, uno o dos escapes más cambian el veredicto CP.
- No se promueve. Ni s6 ni el ensamble bajan la Pfa de VS2 de ~10 % con la cota cumplida: el límite parece físico (captura de 1 ms, débil junto a vecino fuerte). Por eso se implementó la confirmación con VS1 (abajo).

**VS2 + confirmación con VS1 (09/12/2026, `graficas_eval_v3c/conf_vs1/`)**: capturas sintéticas pareadas, la misma escena en VS2 y en VS1 centrada en el canal (~2 300 ocupados en mezcla v3 y ~2 900 en v3b por conjunto). Con VS2 en 0.20 (solo elige candidatos) y VS1 en su umbral calibrado:

| Test (semillas 501/502, evaluado por el verificador) | Ocupados declarados libres (cota CP95) | Pfa efectiva | VS1 por canal liberado |
|---|---|---|---|
| ensamble, VS1 0.0412, mezcla v3 / v3b | 6/2380 (0.0050) / 6/2928 (0.0040) | 2.0 % / 5.0 % | 1.03 / 1.08 |
| s6, VS1 0.0179, mezcla v3 / v3b | 3/2380 (0.0033) / 4/2928 (0.0031) | 5.4 % / 10.1 % | 1.03 / 1.07 |
| VS2 sola en 0.20 (s6 / `modelos_v3`), mezcla v3b | 44/2928 (0.019) / 185/2928 (0.071) | — | — |

- Frente a VS2 sola en su umbral seguro (Pfa 10-17 %), el ensamble con confirmación baja la Pfa a 2-5 % con la cota cumplida.
- Los errores de VS2 y VS1 están muy correlacionados (Spearman de logits en ocupados 0.95-0.98): la seguridad viene de que la VS1 es mejor, no de multiplicar dos errores. VS2 sirve de filtro (de ~1.7-2.1 a ~1.05 VS1 por canal liberado).
- VS2 baja (≈ 0.015) revocaría canales confirmados el 26-29 % de las veces en 5 lecturas; con 0.20, 1-8 %.
- La celda VS2 0.20 se eligió tras ver el test 201/202; se confirmó en 401/402 y en 501/502 (semillas nuevas).
- **Con lo que trae hoy el código** (`modelos_v3`, 0.20/0.20) la confirmación sola no alcanza: mezcla v3b 90/2928, cota 0.037. Cumplir requiere bajar VS1 a 0.0412 con el ensamble (o 0.0179 con s6): **decisión humana**, `nucleo.py` sigue en 0.20/0.20.
- Supuestos: sintético, escena estática entre VS2 y VS1, vigencia de 30 s provisional.
- El ONNX del ensamble usa datos externos (`.onnx` + `.onnx.data`): copiar los dos al desplegar.

Para reproducir:

```bash
python generar_dataset_sintetico.py --n_muestras 12000 --salida ./dataset_v3
python entrenamiento.py --modo entrenar --dataset ./dataset_v3 --salida ./modelos_v3 --epocas 60
MPLBACKEND=Agg python evaluar_modelo.py --dataset ./dataset_v3
```

---

## Roadmap

- [x] Pipeline completo: módulos `nucleo.py` / `inferencia.py` / `entrenamiento.py`, pérdidas enmascaradas, exportación ONNX, inferencia con OpenVINO/CPU
- [x] **Modelo v3 (07/12/2026):** capturas de 18.432 MHz (VS1/VS2, 19 posiciones, canales 14-51), Welch sobre toda la captura, dB sobre piso calibrado, salida por tramos con agrupación por máscara, margen medible, generador I/Q, evaluación Pd vs SNR contra detector de energía, `SpectralOccupancyMap` con fuente y evidencia parcial
- [x] **Pipeline del dataset real v3 en software (08/12/2026):** formato de sesión SC16, `calibrar_piso.py`, `recolector_app.py`/`recolector_bladerf.py` en modo bladeRF, `etiquetar_rnf.py --sesion-bladerf`, `construir_dataset.py` y simulador de sesiones; probado de punta a punta solo con datos simulados (§5)
- [ ] Medir en banco, con `calibrar_piso.py`, el piso de RX2 por ganancia, la banda útil real y la fuga DC (Prueba 4a-0); verificar antes el script de `bladeRF-cli` (`--dry-run`). Si la banda o la fuga salen de rango, ajustar `MEDIA_BANDA_UTIL_MHZ`/`corregir_dc_offset` y el generador, y reentrenar
- [ ] Capturar el dataset real v3 según `protocolo_dataset_real.md` y construirlo con `construir_dataset.py`
- [x] **Ajuste y recalibración preparados (09/12/2026):** `entrenamiento.py --modo ajustar`, `recalibrar_umbral.py` y `herramientas/prueba_e2e_simulada.py`, probados solo con datos simulados (§5)
- [ ] Evaluar el modelo sintético sobre capturas reales, ajustarlo con `--modo ajustar` y decidir el umbral con `recalibrar_umbral.py` (requiere ≥299 ocupados por ámbito en val)
- [x] **Diagnóstico de VS2 y TV analógica (09/12/2026):** umbral por geometría, generador con NTSC fuera de canal y refuerzo de vecinos, candidato `modelos_v3b` (§Métricas)
- [x] Receta v3b con 6 semillas y checkpoint por criterio de seguridad; umbrales VS2 0.0153 / VS1 0.0179 propuestos para s6 (§Métricas)
- [x] Ensamble de las 6 semillas (`--modo ensamblar`, `modelos_v3b_ens`): baja la Pfa VS2 solo 0.5-1.6 puntos y falla VS1 en el test de `dataset_v3`; no se promueve (§Métricas)
- [x] Confirmación con VS1 antes de liberar en `SpectralOccupancyMap` (`pendiente_vs1`, `cola_confirmacion_vs1()`); con el ensamble y VS1 en 0.0412 cumple la cota con Pfa 2-5 % en sintético (§Métricas)
- [ ] Decidir si se promueve el ensamble con VS2 0.20 / VS1 0.0412 (o s6 con 0.0179), y agregar la ventana re-sintonizada de duración VS1 a `claudedocs/arquitectura_enlace_datos.md` §2.5
- [ ] Detección por prefijo cíclico para bajar del límite del detector de energía (`claudedocs/espectro_tv_digital_peru.md` §7.4)
- [ ] Integración con el `CognitiveEngine`: disparador D1, Top 4, Formatos A/B/D
- [ ] Despliegue e inferencia en el Gateway real
- [ ] Pruebas de campo en el enlace piloto urbano (Fase 3)

### Ideas de IA adicionales (propuestas 09/11/2026, revisadas 07/12/2026)

Propuestas, no decididas. Regla común: cada idea se compara contra una
línea base simple (regla fija, PI, tabla) y solo se adopta si le gana.
Contexto del hardware: `SPECS EQUIPOS/SDR_ENLACE`, §"Restricciones de
arquitectura"; ventanas de silencio: `claudedocs/arquitectura_enlace_datos.md` §2.5.

**Prioritarias** (en este orden: 1-2 junto con el rediseño, 3-4 con el dataset nuevo, 5 con el enlace activo)

- [ ] **1. Detector de "señal desconocida" (fuera de distribución).** Un autoencoder sobre el PSD marca como ocupado lo que no reconoce. Prueba inmediata: entrenar sin NTSC y medir si detecta las muestras de `--prob_ntsc` (el v3, sin NTSC en el entrenamiento, declara libre el 1.5-5.2 % según la corrida; §Métricas).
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

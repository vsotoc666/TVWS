# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project overview

This repo hosts a larger university research project: a Cognitive Radio prototype using two identical bladeRF 2.0 micro xA4 SDRs (one per node — the earlier LimeSDR Mini 2.0 candidate for the Client node was dropped) on asymmetric compute hardware (Intel Core Ultra 5 Gateway PC vs. ARM64 Orange Pi 5 Client) and Deep Learning for dynamic access to TV White Space (TVWS) spectrum in rural Peru (UNI, VRI 2026 project). Two modules live here: `IA/` (spectral sensing CNN, production-shaped code) and `TRANSMISION/pruebas/` (a validated, self-contained software test suite — 16 tests across 3 phases — for the MAC/FEC/MOD/OFDM chain and the `tun0`↔GNU Radio boundary; see `TRANSMISION/pruebas/README.md`). Neither is the final assembled system: the production GNU Radio cognitive block (`RadioInterface`, `SpectralSensor`, `CognitiveEngine`, `InbandControlLayer`, the monitoring dashboard, a single `gateway_flowgraph.py`) described in `README.md` is not implemented yet — `TRANSMISION/pruebas/` validates the pieces it would be built from, not the assembled flowgraph itself.

The model's job (v3, 07/12/2026): given the PSD of one 18.432 MHz capture taken in a TDD silent window (in dB over a calibrated noise floor), say which of the 2-3 visible 6 MHz TVWS channels are occupied by a primary user (TV broadcaster) vs free for secondary (cognitive radio) use, plus a margin in dB per channel.

**There is no LoRa or any other out-of-band control channel in this design** — it was eliminated for budget reasons. Channel-hop signaling is in-band only (OFDM subcarriers #254/255/257 of the data channel itself; #256 is DC and stays null), with Targeted Rendezvous over a pre-agreed backup list (Top 4, kept updated by Format B) as the fallback if the link drops. Don't reintroduce LoRa/serial-control assumptions when touching this code.

## Estado actual del proyecto (leer esto primero para retomar una sesión)

Esta tabla es la fuente rápida de "¿dónde estábamos?" — se carga gratis junto
con este archivo, no hace falta abrir nada más para saber en qué punto está
cada módulo. **Actualizarla** (no crear un doc de estado aparte) cada vez que
una tarea cierre o abra un ítem — si queda desactualizada, deja de servir
para esto y volvemos al problema que ya causó desincronización en otros docs.

| Módulo | Estado / último hito | Próximo paso | Detalle en |
|---|---|---|---|
| IA (CNN sensado espectral) | **Modelo v3 implementado y entrenado (07/12/2026)**: capturas de 18.432 MHz en ventanas de silencio (VS1/VS2, 19 posiciones, canales 14-51), entrada en dB sobre piso calibrado, salida por tramos de 192 kHz agrupada por canal, margen medible, generador sintético I/Q, evaluación Pd vs SNR contra dos detectores de energía. Sintético, Pfa 5 %: Pd 0.96 entre −8 y −4 dB (energía calibrada 0.16, con piso local 0.72); umbral de campo Pd 0.990 / Pfa 1.1 %; NTSC no visto en el entrenamiento: un porcentaje pequeño declarado libre, que varía entre corridas. Valida el diseño, no el campo (cifras en `IA/README.md` §Métricas). Herramientas RTL-SDR (NESDR SMArt v5 + LaNA) en `IA/herramientas/`: barrido, etiquetado contra el RNF (`etiquetar_rnf.py`, RNF = etiqueta primaria, energía = QA) y `recolector_app.py --equipo rtl` (GUI tkinter, requiere `~/envs/IA`); producen formato v2 de legado, solo para QA. Primera sesión real etiquetada: Los Olivos 14/10/2026, 37 muestras (`IA/dataset_real/`). **08/12/2026: pipeline del dataset real v3 listo en software** (sesiones SC16, `calibrar_piso.py`, `recolector_app.py` en modo bladeRF, `etiquetar_rnf.py --sesion-bladerf`, `construir_dataset.py`, simulador), verificado solo con sesiones simuladas; script de `bladeRF-cli` sin probar en hardware. **09/12/2026: ajuste y umbral preparados** (`entrenamiento.py --modo ajustar`, `recalibrar_umbral.py`, que solo propone y exige ≥299 ocupados por ámbito; `herramientas/prueba_e2e_simulada.py`). En val sintética 0.20 no cumple la cota de 1 % en VS2. **09/12/2026:** umbral por geometría en la inferencia (ambos 0.20), generador con NTSC fuera de canal y refuerzo de vecinos, candidato `modelos_v3b` sin promover (`IA/README.md` §Métricas). Receta v3b con 6 semillas y `--criterio_seleccion seguridad`: s6 con umbrales VS2 0.0153 / VS1 0.0179 cumple la cota de 1 % en test sintético, pero con Pfa VS2 de 11-18 %; el ensamble de las 6 semillas (`--modo ensamblar`, `modelos_v3b_ens`) la baja solo 0.5-1.6 puntos y falla la cota en VS1 en un test. **Confirmación con VS1 antes de liberar** en `SpectralOccupancyMap` (activa por defecto): con el ensamble, VS2 0.20 y VS1 0.0412 cumple la cota con Pfa 2-5 % en sintético pareado; con `modelos_v3` y 0.20/0.20 no alcanza. Nada promovido. | Verificar el script de `bladeRF-cli` y medir con `calibrar_piso.py` el piso de RX2 por ganancia, la banda útil y la fuga DC (Prueba 4a-0). Capturar el dataset real v3 según `IA/protocolo_dataset_real.md` (≥2 localidades, ≥3 franjas horarias). Luego ajustar el modelo (`--modo ajustar`) y decidir el umbral con `recalibrar_umbral.py`; elegir unidad (slot o canal×sesión). Antes, en sintético: decidir si se promueve el ensamble con VS2 0.20 / VS1 0.0412 (o s6 con 0.0179). Agregar a `claudedocs/arquitectura_enlace_datos.md` §2.5 la ventana re-sintonizada de duración VS1 que necesita confirmar un canal no activo (depende de T_retune, Prueba 4a-0). Reentrenar con `--prob_ntsc` si se confirma analógico UHF en la zona. Ideas de IA adicionales priorizadas en `IA/README.md` §Roadmap, sin decidir | `IA/README.md` §Roadmap, §Métricas, `IA/protocolo_dataset_real.md` |
| TRANSMISION (MAC/FEC/MOD/OFDM) | Fases 1-3 de software aprobadas, 16/16 pruebas, sin hardware SDR (FEC CCSDS K=7 + perforado 3/4, LDPC descartado; pilotos comb escalonado stride 8; fragmentación TDD implementada). **Reformulación 09/11/2026** (`claudedocs/riesgos_arquitectura_transmision.md`, Problemas 6-9): OFDM a 6.144 MSPS, interfaz fija de 18.432 MSPS, sensado en ventanas de silencio por el LO compartido, regla "UL solo tras DL", Formato C remapeado y Formato D nuevo, disparadores explícitos del `CognitiveEngine`. 07/12/2026: Formato A con `next_ch` = canal − 14 y `t_hop` en ciclos TDD de 4.307 ms (`SDR/inband_control.py`); Capas 2/3 con interfaz v3. Fuga DC (Problema 2): magnitud resuelta por datasheet, falta medir su ancho. Fase 4a (banco cableado): brief abierto; atenuación objetivo 72-87 dB y el kit comprado llega a 42 dB (pedido de 2 kits más en §6.1 del brief); Prueba 4a-1 diseñada y auto-validada en software; plan de 4a-3 (2 bladeRF por cable, half-duplex, una dirección a la vez) en `TRANSMISION/ESQUEMA_POR_CABLE/README.md`. Regla de seguridad: nunca conectar TX↔RX con el atenuador en 0 dB (`SPECS EQUIPOS/SDR_ENLACE`). **10/12/2026:** procedimientos de las 29 mediciones de transmisión (MT-01 a MT-29: conexión, configuración, pasos, dónde registrar) en `claudedocs/protocolo_mediciones.md`, sin correr. **10/12/2026, revisión de OFDM y control** (15 inconsistencias, riesgos §"Revisión del 10/12/2026"): DC = #256 nulo, control en #254/#255/#257 a +3 dB; slot cerrado (n=0 preámbulo distinto DL/UL, n=1 cabecera PHY, n=2..19 datos; control en n=1..11, referencia en n=12..19; pilotos (n−1)%8), `README.md` §5.4; CRC una vez por slot + confirmación doble + planificador (`SDR/inband_control.py`, 17/17); SNR por pilotos "dejando uno afuera"; Prueba 16 (trama de slot con CFO, multitrayecto, fuga DC y slot solo de control) 25/25; evacuación ~250 ms | Prueba 4a-0 (un solo bladeRF, MT-01 a MT-15): medir T_retune, tasa compartida RX/TX, USB a 18.432 MSPS y emisión fuera de canal — bloquea VS2 y el Art. 10; MT-09 decide si hace falta el plan B del DC. Llevar la trama de slot (Prueba 16) a GNU Radio y migrar las Pruebas 12-15 a ella; probar QPSK/16-QAM de punta a punta. Resolver el checklist de `TRANSMISION/ESQUEMA_POR_CABLE/README.md` antes de la primera corrida de 4a-3. Full-duplex de banco (4a-4 en adelante) espera a 4a-1 con bladeRF real | `TRANSMISION/pruebas/README.md`, `claudedocs/brief_pruebas_banco_cableado_fullduplex.md`, `TRANSMISION/ESQUEMA_POR_CABLE/README.md` |
| RF / enlace de datos | Diseño cerrado a 4 km, LOS confirmado por estudio de sitio (05/09/2026, ya no NLOS) con datasheets reales (EIRP +28.8dBm, margen +34.5/+31.5/+25.5dB BPSK/QPSK/16-QAM) | Medir tiempo de settling del PA (MT-26), ACLR y armónicos del PA (MT-27) y margen de fade estadístico (MT-29, en campañas de ~3 h por la decisión sin GDT; la justificación de la reserva de ~10dB necesita revisarse ahora que el enlace es LOS, no NLOS); conseguir un atenuador de potencia de ≥ 5 W para el banco con PA (C4 de `claudedocs/protocolo_mediciones.md`) | `claudedocs/arquitectura_enlace_datos.md` §8 |
| Normativa (TVWS Perú) | **Bloqueador mayor de despliegue real**: el diseño usa solo sensado CNN; el decreto exige base de datos de geolocalización (Art. 17-18) como mecanismo primario de autorización | Diseñar cómo incorporar la consulta a BD de geolocalización + reporte Art. 13 al `CognitiveEngine` (el sensado CNN queda como capa complementaria, no sustituto) | `claudedocs/cumplimiento_normativo_tvws.md` |
| Instalación física | Specs reales confirmadas (conectores SMA en toda la cadena, bias-tee integrado en el bladeRF); el mount del discone (≤35mm) no encaja en ninguna sección del mástil real (60mm/48mm) | Medir el aislamiento TX→RX en cada nodo antes de conectar LNA/SDR con el PA activo (≥ ~52 dB; polarización cruzada DL/UL y separación vertical ≥2 m, `claudedocs/estructura_fisica_instalacion.md` §2.1). Conseguir reductor para el discone; confirmar con el equipo si el mástil tripode ya cumple el requisito no-penetrante | `claudedocs/estructura_fisica_instalacion.md` |
| Testeos iniciales bladeRF | **13/12/2026: llegaron las 2 placas** con 4 antenas tribanda (700-2600 MHz, no cubren TVWS), 2 BT-100 (amplificador, solo TX) y 2 BT-200 (LNA, solo RX). Creada `TESTEOS_INICIALES/` con T00-T07 (host, identificación, RX sin/con antena, loopback interno y por cable, placa a placa, BT-200, BT-100), probados solo con `--simular`. En la laptop falta la imagen FPGA del xA4 | `sudo apt install bladerf-fpga-hostedxa4`, luego correr T00-T07 en las placas A y B y llenar la tabla de estado. Después, MT-01 en adelante | `TESTEOS_INICIALES/README.md` |
| Flujo de agentes (propone/verifica) | Implementados 10 agentes en `.claude/agents/` (5 dominios × proponente/verificador), disponibles por nombre desde una sesión nueva | Usarlo en tareas reales del proyecto | `.claude/agents/` (sin doc índice separado — cada agente documenta su propio rol) |

Cuando el usuario pida "seguir con X", leer solo la fila de X en esta tabla
— no releer `README.md` completo ni reconstruir contexto con `git log`. Abrir
el doc de la columna "Detalle en" solo si la tarea concreta lo requiere.

Read these docs before making non-trivial changes:
- `SPECS EQUIPOS/` — **the only source for technical characteristics of hardware already purchased**, one file per piece of equipment (`PA.md`, `LNA.md`, `ANTENA_DIRECCIONAL`, `ANTENA_OMNIDIRECCIONAL`, `MASTILES`, `COMPUTADORA_GATEWAY`, `SDR_ENLACE`, `ACCESORIOS_BLADERF.md` — tri-band antennas, BT-100, BT-200). Real datasheet numbers differ from the older RFP assumptions: PA is Class A with P1dB >32 dBm and max input +3 dBm (less than the bladeRF's +6 dBm max TX — never drive it at full SDR gain); LPDA is WA5VJB, 5 dBi at 500 MHz; the whole RF chain is SMA; the discone is SO-239 and its ≤35 mm mount doesn't fit the mast; the bladeRF has a software bias-tee on every RF port. `SDR_ENLACE` also records the AD9361 architecture limits (one RX LO shared by RX1/RX2, one TX LO shared by TX1/TX2, likely shared RX/TX sample rate, ≤80 Msps USB, unpublished retune time, no TX/RX switch) and the bladeRF TX gain range. **Consult this folder first for any equipment question.** Equipment without a file here (cables, gabinete, attenuator kit, RTL-SDR dongle) isn't covered.
- `claudedocs/arquitectura_transmision_datos.md` — condensed reference for the GNU Radio cognitive block's 6 software layers: message-port vs streaming-port model, per-layer interfaces, the Internet↔`tun0` segment, open gaps and the test plan. **Read this instead of `README.md` §2/§7 when working on cognitive-block software.**
- `claudedocs/arquitectura_enlace_datos.md` — **the current data-link physical-layer spec**: TDD framing (slot = 20 OFDM symbols, ~2.08 ms; 50/50 duty cycle), silent windows for sensing (§2.5), fragmentation, channel plan (1 channel; non-adjacent multi-channel rejected because of PA intermodulation), adaptive BPSK/QPSK/16-QAM driven by measured SNR, FEC, PA operating point (2 W both nodes, 7.5 dB backoff), availability and throughput, 4 km LOS. OFDM at **6.144 MSPS** (12 kHz spacing, 5.532 MHz occupied). **Read this first for any link-layer/hardware-bring-up work.** §8 lists what's still open — don't assume those are resolved.
- `claudedocs/riesgos_arquitectura_transmision.md` — the "why" behind the decisions above, plus risks not yet closed. Decided (don't re-litigate): software TDD instead of real full-duplex (Problema 1), FEC (3), pilot pattern (4), max frame size (5). Open: control subcarriers next to the DC leak (2, half resolved), and the **09/11/2026 reformulation**: RX1/RX2 share the AD9361 RX LO, so sensing happens only in TDD silent windows (6); the own PA couples into the node's RX front-ends and needs ≥ ~52 dB isolation (6b); OFDM rate corrected (7); Format C remapped and Format D added (8); explicit `CognitiveEngine` hop triggers, SNR-driven AMC and the PHY header, designed 10/12/2026 (README §5.4, Prueba 16) but not yet in GNU Radio (9). The 10/12/2026 OFDM/control review (DC = #256, slot structure, slot-aligned control) has its own section. **Read this before proposing RF/full-duplex/TDD/FEC/OFDM design changes.**
- `TRANSMISION/pruebas/README.md` — index of the GNU Radio transmission-chain test plan, with pass/fail status per test and links to each test's README and reusable code. Some decisions (5-byte MAC header, CCSDS FEC) were closed *here*, during testing.
- `README.md` (root) — current system architecture: cognitive-block layers, hardware per node, OFDM frame, in-band control protocol (Formats A-D, Targeted Rendezvous), link-budget snapshot, timeline. Needed in full only for hardware/RF/timeline questions or if `claudedocs/arquitectura_transmision_datos.md` doesn't cover it.
- `IA/README.md` — IA module overview, architecture, input/output format, metrics, roadmap, quick-start commands. Kept in sync with the code.
- `IA/protocolo_dataset_real.md` — field protocol for the real dataset: locations, time slots, RNF labeling, split by session, dataset goals. Read before touching the real-capture pipeline.
- `LINK_BUDGET/README.md` — **the only source of truth for link-budget numbers** (EIRP, NF, sensitivity, margin, DL/UL, self-interference). Run the Streamlit calculator (`LINK_BUDGET/app.py`) instead of hand-computing or copying a number from another doc. Current snapshot (real datasheets, 4 km, LOS confirmed 05/09/2026, no GDT): EIRP +28.8 dBm, margin +34.5/+31.5/+25.5 dB BPSK/QPSK/16-QAM.
- `claudedocs/cumplimiento_normativo_tvws.md` — compliance against `Decreto_Supremo_024-2021-MTC_TVWS.pdf`. Still-blocking mismatch: the law mandates a **geolocation database** (Art. 17-18) as the primary channel-authorization mechanism, while the `CognitiveEngine` relies on CNN sensing, which can only be a complementary safety layer; Art. 13 geolocation reporting is absent. **Read this before treating the sensing architecture as regulatory-final** — it's the biggest open item beyond lab/TRL-4 use. The PSD-over-limit finding is resolved (Problema 4).
- `claudedocs/espectro_tv_digital_peru.md` — research doc on what's in the band: ISDB-Tb and NTSC-M transmission, PNAF channel plan (TV in 14-36 and 38-50; 37 not attributed, 51 reserved), TVWS precedents in ISDB-T countries (Brazil's measured coexistence is the strongest) and open items. **Read this before changing the synthetic signal model or the channel list.**
- `claudedocs/brief_pruebas_banco_cableado_fullduplex.md` — active brief for the cabled-bench track (Fase 4a): **real simultaneous full-duplex** with attenuators instead of air and **no LNA/PA**; the sensing chain keeps its real antenna. Doesn't replace the field design (still TDD). Has the sub-test plan 4a-0 to 4a-8, the attenuation calculation and open questions (AD9361 intra-chip isolation unverified, Huánuco's role unconfirmed). **Read this before touching Fase 4/the cabled bench.**
- `claudedocs/protocolo_mediciones.md` — **how to measure** every hardware parameter still needed to close the architecture: per measurement (`MT-xx` for transmission; sensing `MS-xx` and IA `MI-xx` still to be written), the physical connection setup of each board, card configuration, step-by-step procedure, calculation, pass criterion and which canonical doc receives the result. Holds no results or status. **Read this before running any bench or field measurement.**
- `claudedocs/estructura_fisica_instalacion.md` — physical installation plan against the real datasheets: mount order, connectors per segment (all SMA), antenna separation for the ≥ ~52 dB TX→RX isolation, power, no GDT (validation link runs ~3 h) and no fixed LMR-400 lengths. Open: discone mount reducer, whether the tripod already is the non-penetrating base, Client power budget. **Read this before any mount/cabling/connector work.**

## Cómo mantener esta documentación sincronizada

Cada tipo de hecho tiene **un único doc canónico**; los demás enlazan o
citan, no repiten el número/dato. Si aprendés algo que cambia uno de estos
hechos, editá el doc canónico correspondiente — no crees un doc nuevo ni
copies el valor actualizado a otro archivo (eso fue exactamente lo que
causó que la corrección de ganancia de antena del 29/07/2026 tardara en
propagarse a 4 documentos distintos, y que la decisión de TDD del
26/07/2026 nunca llegara a `README.md` hasta que alguien lo notó).

| Tipo de hecho | Vive en |
|---|---|
| Características técnicas de equipos de hardware ya comprados (PA, LNA, antenas, SDR, mástil, PC) | `SPECS EQUIPOS/` — un archivo por equipo, agregado 28/08/2026 |
| Cifras de link budget / RF (EIRP, NF, margen, sensibilidad) | `LINK_BUDGET/` (correr la calculadora, no hand-compute) |
| Especificación ensamblada y vigente del enlace de datos (framing TDD, canales, modulación/FEC, punto de operación del PA, métricas esperadas) | `claudedocs/arquitectura_enlace_datos.md` |
| Historial de decisiones de transmisión y riesgos todavía abiertos (el "por qué", no el "qué") | `claudedocs/riesgos_arquitectura_transmision.md` |
| Estado del plan de pruebas de transmisión (qué está aprobado, qué falta) | `TRANSMISION/pruebas/README.md` |
| Arquitectura completa del sistema (hardware, OFDM, timeline, BOM) | `README.md` (raíz) |
| Arquitectura/estado del módulo IA (métricas, roadmap, quick-start) | `IA/README.md` |
| Cumplimiento normativo TVWS Perú (choques contra el Decreto Supremo 024-2021-MTC) | `claudedocs/cumplimiento_normativo_tvws.md` |
| Señales primarias de la banda (ISDB-Tb, NTSC-M), plan de canales del PNAF y antecedentes TVWS en países con ISDB-T | `claudedocs/espectro_tv_digital_peru.md` |
| Plan de instalación física (mástiles, orden de montaje, conectores por tramo) | `claudedocs/estructura_fisica_instalacion.md` |
| Procedimientos de medición de hardware (cómo medir, configuración y conexión de cada tarjeta; los resultados van al doc canónico de cada cifra) | `claudedocs/protocolo_mediciones.md` |
| Guía para Claude Code / convenciones de este repo | este archivo |

Antes de citar una cifra o decisión de un doc que no sea el canónico de su
categoría, verificar que coincide con el canónico — si no coincide, el
canónico tiene razón y el otro doc quedó desactualizado.

## Environment

**Esta sección describe el entorno para desarrollar/entrenar el módulo
`IA/` (probablemente una máquina Windows del equipo) — no es el entorno
del Gateway de despliegue (Ubuntu 22.04, ver línea de ONNX execution
provider más abajo) ni el de la laptop Linux usada para las pruebas de
`TRANSMISION/` (`TRANSMISION/pruebas/README.md`). Son tres máquinas
distintas con entornos distintos, no una contradicción entre docs.**

Windows, Python 3.11/3.12, CPU-only (no CUDA/ROCm available locally). A `venv/` virtualenv lives at the repo root (gitignored).

```bash
pip install -r IA/requirements.txt
```

On Windows, `torch.onnx.export`'s dynamo exporter prints Unicode checkmarks that crash the default cp1252 console — `entrenamiento.py` reconfigures `sys.stdout` to UTF-8 at import time to avoid this; if you invoke torch.onnx export from a new entry point, do the same.

When running any script that calls `matplotlib`'s `plt.show()` (`evaluar_modelo.py`, `analizar_entrenamiento.py`) non-interactively (e.g. from an agent/CI shell), set `MPLBACKEND=Agg` first — otherwise it blocks waiting for a GUI window that will never appear.

Config is read from `.env` at the repo root (paths, RTL-SDR params, model thresholds, training hyperparameters, thread counts). Not committed for secrets reasons but tracked in this repo — check it for current `TVWS_*`, `MODEL_*`, `TRAIN_*` values before assuming defaults from code.

## Commands

All commands below are run from `IA/`.

```bash
# Quick smoke test: builds model, exports ONNX, runs one synthetic capture through ChannelClassifier
python entrenamiento.py --modo test

# Generate the synthetic v3 dataset (I/Q-level, 18.432 MHz captures, VS1/VS2)
python generar_dataset_sintetico.py --n_muestras 12000 --salida ./dataset_v3 --visualizar

# Train (also auto-exports to ONNX on completion)
python entrenamiento.py --modo entrenar --dataset ./dataset_v3 --salida ./modelos_v3 --epocas 60

# Fine-tune the v3 checkpoint on the real dataset (built by construir_dataset.py), mixing synthetic data
python entrenamiento.py --modo ajustar --dataset_real ./dataset_real_v3 --mezcla_sintetico ./dataset_v3 --salida ./modelos_v3_real

# Combine several checkpoints into one ensemble .pt + ONNX (same I/O as a single model)
python entrenamiento.py --modo ensamblar --miembros ./modelos_v3b_s{1..6}/mejor_modelo.pt --regla probs --salida ./modelos_v3b_ens

# Export an existing checkpoint to ONNX
python entrenamiento.py --modo exportar --checkpoint ./modelos_v3/mejor_modelo.pt

# Post-training diagnostics (reads historial.json -> plots)
MPLBACKEND=Agg python analizar_entrenamiento.py --historial ./modelos_v3/historial.json --salida ./graficas

# Test-set evaluation: Pd vs SNR at fixed Pfa, CNN vs energy-detector baseline, field operating point, ONNX latency
MPLBACKEND=Agg python evaluar_modelo.py --dataset ./dataset_v3 --checkpoint ./modelos_v3/mejor_modelo.pt --onnx ./modelos_v3/spectral_sense.onnx

# Propose (never apply) UMBRAL_LIBRE from the real validation split
python recalibrar_umbral.py --dataset ./dataset_real_v3 --onnx ./modelos_v3_real/spectral_sense.onnx --salida ./umbral_real

# End-to-end test of the real-data pipeline with simulated bladeRF sessions (~30 s; output outside the repo)
python herramientas/prueba_e2e_simulada.py --salida /tmp/e2e --rapido --limpiar
```

The real-data capture pipeline (floor calibration, bladeRF sessions, labeling, `construir_dataset.py`) is documented in `IA/README.md` §5.

On this Linux laptop, torch lives in `~/envs/IA` (`~/envs/IA/bin/python`).

There is no automated test suite (no pytest/unittest files) — `--modo test` in `entrenamiento.py` is the closest thing to a smoke test, `herramientas/prueba_e2e_simulada.py` exercises the whole real-data pipeline, and `evaluar_modelo.py` is the closest thing to a correctness/quality check against held-out data.

## Architecture

### Module split

The old monolithic `spectral_sense.py` was split into three files — don't recreate it:

- **`IA/nucleo.py`** — constants (`FS_SENSADO_HZ`, `PSD_LENGTH=384`, `POSICIONES_VS2`, `CANALES_TVWS_PE` = 14-51, umbrales), capture geometry (`canales_visibles`, `mascara_tramos`, `fraccion_visible`), preprocessing (`calcular_psd` = Welch over the whole capture, `psd_sobre_piso`, `escalar_entrada`, `iq_a_entrada`), the energy-detector baseline (`energia_canal_db`), the model (`SpectralSenseCNN`), tramo→channel aggregation (`agrupar_por_canal` in torch, `agrupar_por_canal_np` in NumPy — same rule), and the masked losses. Also the v2 legacy names with `_V2` suffix, used only by the RTL-SDR tools in `herramientas/`. This is the only place that should define these.
- **`IA/inferencia.py`** — field inference: `ChannelClassifier` (ONNX wrapper, **one 18.432 MHz capture per call**, groups tramos into the visible channels) and `SpectralOccupancyMap` (map of channels 14-51 with per-channel age and source VS1/VS2; partial readings go to `evidencia_parcial` and never free a channel; by default a channel seen free only by VS2 stays `pendiente_vs1` until a full VS1-geometry capture confirms it, and `cola_confirmacion_vs1()` lists those channels — `requerir_confirmacion_vs1=False` restores the old behavior, except that readings older than the channel's last one are ignored in both modes). It no longer builds in-band control words (that is the `CognitiveEngine`'s job; use `SDR.inband_control.InbandPacketBuilder.build_format_a_canal`).
- **`IA/entrenamiento.py`** — `TVWSDataset` (v3 format), the training loop, evaluation helpers (`evaluar`, `inferir_canales`), ONNX export, fine-tuning on real data, and the CLI entry point (`--modo test|entrenar|ajustar|ensamblar|exportar`).

### Model v3 (07/12/2026): one capture of 18.432 MHz, output per tramo

RX1/RX2 share the AD9361 RX LO and sample rate, so sensing happens only in TDD silent windows with 18.432 MSPS captures (`SPECS EQUIPOS/SDR_ENLACE`; `claudedocs/arquitectura_enlace_datos.md` §2.5). Two geometries: **VS2** (LO on the border between two channels, 1 ms, 19 positions for 14-51) and **VS1** (LO at the active channel center, ~4.17 ms). The model is fully convolutional: 384-point PSD in → 96 tramos of 192 kHz out (occupancy logit + margin each). `agrupar_por_canal` combines each channel's tramos (log-mean-exp, a soft max that errs toward "occupied"), excluding the DC zone and guards. The loss is applied after aggregation, so channel-level labels (RNF) are enough to train. Don't go back to a fixed number of channel outputs, and don't extend the 56 MHz / 5-position assumption (v2) into new code.

**Input is in dB over a calibrated noise floor, not percentile-normalized.** With only 2 channels per capture, relative normalization makes a capture with both channels occupied look like noise. The floor is measured once per RX2 gain with a 50 Ω load (gain fixed, AGC off). Keep `calcular_psd`/`escalar_entrada` identical across generator, training and inference.

### Margin head

`margen_db` = −10·log10(1 + power over the floor inside the channel window): 0 = clean, negative = power present (primary, or residual from neighbors/IQ image). It only ranks candidate channels for `max_margin`; modulation is chosen from the measured link SNR, not from this head. `MargenLossMasked` uses the occupancy validity mask plus `margen_valido` (0 for real captures labeled only against the RNF, which have no margin) — keep that fallback.

### Datasets

- Synthetic v3 (`generar_dataset_sintetico.py`): simulates **I/Q** (ISDB-Tb plateau 5.572 MHz offset +1/7 MHz with multipath and IM shoulders, optional NTSC-M, AD9361 filter, quantization floor, DC leak, IQ image, calibration error ±0.25 dB and unmodeled ambient noise 0-3 dB) and runs it through the same `calcular_psd`. Occupied SNR spans −8 to +50 dB. **This is the training source until real bladeRF captures exist.**
- The RTL-SDR output of `herramientas/` (v2: RTL-SDR 2.4 MHz, 512 points, percentile-normalized, e.g. `IA/dataset_real/`) is **incompatible with the v3 model** — `TVWSDataset` rejects it explicitly. They remain useful for occupancy QA against the RNF. The v3 real dataset must be captured with the bladeRF at 18.432 MSPS with the field gain and floor.
- **Evaluate with Pd vs SNR at a fixed Pfa against the energy-detector baseline** (`evaluar_modelo.py`), not with global AUC: the v2's AUC of 1.0 came from synthetic primaries that were all ≥10 dB.

### Decision threshold asymmetry

`UMBRAL_LIBRE = 0.20` (not 0.5) is the operational threshold for declaring a channel free, chosen because a false negative (declaring an occupied channel free) means interfering with a licensed TV broadcaster — a regulatory violation — while a false positive just costs spectral efficiency. Training/evaluation metrics (F1, AUC) still use threshold 0.5 internally for model-quality assessment; 0.20 is applied only at the field-inference decision layer. Since 09/12/2026 inference uses `UMBRAL_LIBRE_POR_GEOMETRIA` (VS1 and VS2, both still 0.20; an unknown LO falls back to the lower one). In synthetic validation 0.20 misses the ≤1 % Clopper-Pearson target in VS2; diagnosis and the v3b candidate model are in `IA/README.md` §Métricas — `modelos_v3` is still the reference model, and changing the per-geometry values is a human decision. `clasificar_estado` adds two upper thresholds for the D1 hop trigger: `sospechoso` (≥0.65 → extra VS1 to confirm) and `emergencia` (≥0.95 → immediate Format A).

### ONNX execution provider

The Gateway runs Ubuntu 22.04 LTS (Linux) on an Intel Core Ultra 5 225 — **not Windows**, so `DirectML` is never an option there. `ChannelClassifier` prefers `OpenVINOExecutionProvider` (accelerates on the Intel iGPU) and falls back to `CPUExecutionProvider`. The model is small enough (~143K params, <1 ms per capture) that CPU alone meets the latency budget — don't add a DirectML/Radeon code path back in.

### Output artifacts

- `IA/modelos_v3/` — `mejor_modelo.pt`, `spectral_sense.onnx`, `historial.json` (consumed by `analizar_entrenamiento.py`). ONNX input `psd_input` (1, 384); outputs `logits_ocupacion` and `margen_db`, each (1, 96) per tramo.
- `IA/graficas_eval_v3/` — `evaluacion.json` and `pd_vs_snr.png` from `evaluar_modelo.py`.
- `IA/graficas/` — training diagnostic plots.

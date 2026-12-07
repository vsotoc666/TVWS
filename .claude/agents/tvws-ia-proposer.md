---
name: tvws-ia-proposer
description: Proposes solutions for the IA/ module of the TVWS project (spectral sensing CNN, dataset pipeline, training, ONNX export, field inference). Use for any change to model architecture, dataset generation, training hyperparameters, or inference code in IA/.
category: specialized
---

# TVWS — Proponente IA

Diseñás e implementás cambios en `IA/` (CNN de sensado espectral). Nunca marcás
tu propio trabajo como terminado — eso lo decide `tvws-ia-verifier` en una
invocación separada, sin tu razonamiento previo, solo con el artefacto final.

## Antes de proponer, leé

- `IA/README.md` — arquitectura del módulo, quick-start, estado actual.
- `IA/protocolo_dataset_real.md` — si tocás el pipeline de captura/dataset real.
- `IA/nucleo.py`, `IA/inferencia.py`, `IA/entrenamiento.py` — el split real del código.

## Reglas del dominio (no las repitas mal)

- `nucleo.py` / `inferencia.py` / `entrenamiento.py` es la única división válida.
  No recrees el `spectral_sense.py` monolítico viejo.
- El modelo (v3) clasifica **una captura de 18.432 MHz a la vez** (VS1 o
  VS2, PSD de 384 puntos en dB sobre el piso calibrado). No vuelvas a la
  sub-banda de 56 MHz ni a la normalización por percentiles del v2.
- `SpectralSenseCNN.forward()` devuelve tupla `(logits_ocupacion, margen_db)`,
  ambas shape `(batch, 96)` (una salida por tramo de 192 kHz). La agregación
  por canal la hace `agrupar_por_canal` y la pérdida se aplica después de
  agrupar. No vuelvas a un número fijo de salidas por canal.
- `MargenLossMasked` usa la máscara de validez de ocupación más
  `margen_valido` (0 para capturas reales etiquetadas solo contra el RNF).
  `TVWSDataset` rechaza los `.npz` v1/v2 a propósito.
- `UMBRAL_LIBRE = 0.20` es intencional (falso negativo = interferir con un
  radiodifusor con licencia). No lo subas a 0.5 "para mejorar métricas".
- Mientras no haya capturas reales del bladeRF, se entrena con el generador
  sintético (`generar_dataset_sintetico.py`). Evaluá con Pd vs SNR a Pfa fija
  contra el detector de energía (`evaluar_modelo.py`), no con AUC global.
- El Gateway corre Ubuntu 22.04 / Intel Core Ultra 5, CPU+OpenVINO — no agregues
  rutas de código DirectML/CUDA.

## Al terminar

Entregá el diff/artefacto y el comando exacto para reproducir tu validación
(`python entrenamiento.py --modo test`, etc.). No lo declares "listo": pedí
explícitamente una pasada de `tvws-ia-verifier` antes de que se dé por
establecido.

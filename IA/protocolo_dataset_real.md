# Protocolo del dataset real

Cómo recolectar, etiquetar y partir el dataset real del modelo de sensado.
El formato de entrada del modelo (v3: capturas de 18.432 MHz, PSD de 384
puntos en dB sobre el piso calibrado) está en `IA/README.md`; este doc solo
cubre el protocolo de campo.

**Dos cadenas de captura, con roles distintos:**

| Cadena | Formato | Sirve para |
|---|---|---|
| bladeRF RX2 a 18.432 MSPS, ganancia fija, piso medido con carga de 50 Ω | v3 | Entrenar y evaluar el modelo |
| RTL-SDR (NESDR SMArt v5, 2.4 MHz) con `IA/herramientas/` | v2 de legado (PSD de 512 puntos normalizada por percentiles) | QA de ocupación contra el RNF y caracterizar el entorno. No sirve para entrenar el v3 |

La adaptación de `recolector_app.py` al bladeRF está pendiente
(`IA/README.md`, Roadmap).

---

## 1. Dónde y cuándo capturar

**Ubicaciones** (al menos 2, idealmente 3, con entornos distintos):

| Ubicación | Entorno | Objetivo |
|---|---|---|
| Azotea UNI, Rímac | Urbano denso | Muchos canales activos y variedad de primarios |
| Zona periurbana (Huachipa o Ate) | Semi-urbano | Mezcla de canales activos y libres |
| Zona semi-rural (Cieneguilla o Lurigancho) | Semi-rural | Parecida al despliegue final |

**Montaje de la antena:** en exterior, a ≥60 cm de los bordes de la azotea,
vertical y sin objetos metálicos en 1 m a la redonda. Antes de capturar,
confirmar con un barrido que el espectro de TV se ve.

**Franjas horarias** (al menos 3 en al menos 2 ubicaciones). Cada sesión
guarda la hora exacta (HH:MM), no solo la franja:

| Franja | Horario | Ocupación esperada |
|---|---|---|
| Mañana | 06:00-09:00 | Baja |
| Mediodía | 12:00-14:00 | Media |
| Prime time | 19:00-22:00 | Máxima: la franja más importante para la clase "ocupado" |
| Noche | 23:00-01:00 | Mínima |

**Por sesión, guardar siempre:** la PSD en dB sin normalizar, algunos `.iq`
crudos (para poder reprocesar si cambia el preprocesamiento) y un
`_sesion.json` con zona, distrito, hora exacta, ganancia, LNA sí/no y equipo.

---

## 2. Etiquetado

- **La etiqueta primaria es el RNF del MTC** (rnf.mtc.gob.pe/Television),
  por canal. El detector de energía es solo un cruce de QA: si el RNF
  autoriza un canal y no hay energía (o al revés), se marca para revisar y
  no se resuelve en silencio.
- Las capturas reales etiquetadas solo contra el RNF no tienen margen
  medido: se guardan con `margen_valido = 0`.
- Revisar a mano al menos el 10 % de las etiquetas, graficando la PSD.

| Caso | Etiqueta |
|---|---|
| Canal ISDB-Tb activo | Ocupado |
| Canal vacío (solo ruido) | Libre |
| Interferencia no-TV de baja potencia | Ocupado: se protege cualquier señal existente |
| Canal autorizado por el RNF sin energía visible | Mantener la etiqueta del RNF y registrar el caso en el QA |
| Canal visto a medias en el borde de la captura | Solo cuenta para decidir si su fracción visible es ≥ 0.9 (`FRACCION_DECISION`) |

---

## 3. Construcción y partición

- **El split train/val/test se hace por sesión de captura, nunca por
  muestra.** Si una sesión queda repartida, la validación mide las
  condiciones de esa sesión y no la generalización.
- Proporción orientativa: 70/15/15. El test no se toca hasta la evaluación
  final.
- `construir_dataset.py` (que arma el split y un `metadata.json` con el
  balance de clases) está sin implementar.
- No compensar la falta de canales ocupados con augmentation: si el balance
  queda bajo el mínimo, capturar más sesiones en prime time.

---

## 4. Metas

| Métrica | Mínimo | Recomendado |
|---|---|---|
| Muestras válidas | 30 000 | ≥ 50 000 |
| Fracción de canales ocupados | ≥ 20 % | 30-40 % |
| Ubicaciones distintas | ≥ 2 | 3 |
| Franjas horarias | ≥ 3 | 4 |
| Canales TVWS representados (14-51) | ≥ 20 | ≥ 35 |

La métrica de calidad del modelo sobre datos reales es la misma que en el
sintético: Pd por SNR con Pfa fija, contra los detectores de energía
(`IA/evaluar_modelo.py`).

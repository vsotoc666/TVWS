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

Las herramientas del bladeRF (`recolector_app.py` en modo bladeRF,
`calibrar_piso.py`, `construir_dataset.py`) están listas y probadas solo
con sesiones simuladas; el formato de sesión y los comandos están en
`IA/README.md`, uso rápido §5.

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

**Antes de la primera sesión con una ganancia:** calibrar el piso de RX2
con la carga de 50 Ω (`calibrar_piso.py`). El recolector no deja capturar
sin un piso de la misma serie, ganancia, ancho de banda RF, LNA y bias-tee.

**Por sesión se guarda todo el I/Q crudo** (pesa poco: ~2 MB por barrido
de 19 VS2, incluido el descarte inicial), para poder reprocesar si cambia
el preprocesamiento, más la copia del RNF de ese día. El recolector arma
la carpeta sola (contenido en `IA/README.md` §5).

---

## 2. Etiquetado

- **La etiqueta primaria es el RNF del MTC** (rnf.mtc.gob.pe/Television),
  por canal. El detector de energía es solo un cruce de QA: si el RNF
  autoriza un canal y no hay energía (o al revés), se marca para revisar y
  no se resuelve en silencio.
- Las capturas reales etiquetadas solo contra el RNF no tienen margen
  medido: se guardan con `margen_valido = 0`.
- Revisar a mano al menos el 10 % de las etiquetas, graficando la PSD.
  La corrección se escribe en la columna `etiqueta_revisada` de
  `etiquetas.csv` (1, 0 o −1), nunca en `etiqueta_rnf`: la revisión gana
  sobre el RNF y se conserva si se vuelve a etiquetar.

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
- `construir_dataset.py` arma el split y un `metadata.json` con el
  balance de clases y el avance contra las metas de §4 (las franjas
  cuentan como ≥3 en ≥2 ubicaciones). `--dejar_fuera_localidad ZONA`
  manda una ubicación entera a test, para medir la generalización a un
  lugar no visto.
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

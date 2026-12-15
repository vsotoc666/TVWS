# Testeos iniciales de los bladeRF 2.0 micro xA4

Pruebas de funcionamiento básico de las dos placas recién llegadas: ¿enciende,
se comunica por USB 3, recibe, transmite y funcionan sus accesorios? Van
**antes** de las mediciones MT-xx de `claudedocs/protocolo_mediciones.md`
(Prueba 4a-0 en adelante). Aquí no se miden parámetros de diseño, solo se
confirma que cada placa y cada puerto funcionan.

Esta carpeta es el lugar canónico del **estado** de estos testeos (tabla del §6).
Las cifras de hardware que salgan (versiones, USB) se anotan además donde
indica MT-01.

## 1. Material

| Ítem | Cant. | Specs | Uso aquí |
|---|---|---|---|
| bladeRF 2.0 micro xA4 | 2 | `SPECS EQUIPOS/SDR_ENLACE` | Todo |
| Cable USB 3.0 | 2 | — | Host ↔ placa, sin hub |
| Antena tribanda Nuand (700-2600 MHz) | 4 | `SPECS EQUIPOS/ACCESORIOS_BLADERF.md` | T03, T06. **No cubre TVWS** |
| BT-200 (LNA, solo RX) | 2 | ídem | T06 |
| BT-100 (amplificador, solo TX) | 2 | ídem | T07, solo por cable |
| Kit de atenuadores SMA (1/2/3/6/10/20 dB, 2 W/pad) | 1 | `claudedocs/brief_pruebas_banco_cableado_fullduplex.md` §4.3 | T04, T05, T07 |
| Cables SMA macho-macho, cargas de 50 Ω | — | — | T02, T04, T05, T07 |
| Fuente de 5 V (jack 5.5 × 2.1 mm) | — | `SDR_ENLACE` | Recomendada para T06/T07 (bias-tee) |

Rotular las placas con cinta como **A** (futuro Gateway) y **B** (futuro
Cliente) y anotar el serial de cada una en el §6.

## 2. Preparar el host (una vez)

```bash
bash t00_preparar_host.sh
```

En la laptop de pruebas (13/12/2026) falla un solo punto: **no está la imagen
FPGA del xA4**. Sin ella la placa abre pero no recibe ni transmite. Instalarla:

```bash
sudo apt install bladerf-fpga-hostedxa4   # descarga hostedxA4.rbf a /usr/share/Nuand/bladeRF/
```

Es la versión de FPGA que corresponde a la libbladeRF instalada (paquete
`bladerf` 2021.10). Si al abrir la placa libbladeRF avisa que el **firmware
FX3** es viejo o incompatible, anotar el mensaje y decidir antes de flashear
nada (`bladeRF-cli -f <imagen>` escribe la flash de la placa).

Los scripts de Python usan `~/envs/SDR/bin/python` (numpy + matplotlib) y hablan
con `libbladeRF` directo por ctypes (`comun.py`): el módulo Soapy instalado no
maneja el bias-tee y no hay bindings oficiales de Python instalados. Solo un
programa a la vez puede tener abierta una placa (cerrar `bladeRF-cli`, GNU
Radio, etc.).

## 3. Seguridad

Rigen las reglas de `claudedocs/protocolo_mediciones.md` §1.1. Las que más
pesan aquí:

- **Nunca TX → RX sin atenuación.** Armar la cascada de pads antes de conectar
  el RX. Mínimo 30 dB (T04, T05) y 40 dB con el BT-100 (T07). Los scripts se
  niegan a correr con menos y limitan la ganancia TX para que la potencia
  estimada en el RX no pase de −20 dBm. **Declarar la atenuación real**
  (`--atenuacion_db` = suma de pads).
- **Nada de transmitir por antena** en estos testeos: todos los TX van por cable.
- **Bias-tee apagado** salvo en el puerto con el BT-xxx. Los scripts lo apagan
  en los 4 puertos al empezar.
- **BT-100 solo en TX, BT-200 solo en RX.**
- Puertos sin usar: carga de 50 Ω si hay; si no, anotarlo en `--puertos`.

## 4. Los testeos

Correr en orden, primero con la placa A y después con la B. Cada uno imprime
PASA/FALLA por criterio y guarda un JSON (+ PNG) en `resultados/<etiqueta>/`.
Todos aceptan `--simular` (placa simulada, cifras inventadas) para probar el
script sin hardware; esa salida va a `resultados/SIM_*` y no cuenta como resultado.

| # | Script | Conexión | Qué confirma |
|---|---|---|---|
| T00 | `t00_preparar_host.sh` | Placas enchufadas por USB | Software, FPGA, permisos, **USB 3 real** |
| T01 | `t01_identificar.py` | Solo USB, ningún cable RF | Abre la placa, versiones, FPGA 49 kLE, temperatura, sintonía 473/587/695 MHz y tasa 18.432 MSPS en los 4 puertos. `--probar_biastee` (puertos al aire) conmuta el bias-tee |
| T02 | `t02_rx_sin_antena.py` | RX1, RX2 en 50 Ω | 2 s sin muestras perdidas por RX, sin saturación, el piso sube con la ganancia, RX1 ≈ RX2 |
| T03 | `t03_rx_antena.py` | Antena tribanda en RX1 (y luego RX2) | Cada RX ve señales reales (FM, TV, celular); RX1 ≈ RX2 |
| T04 | `t04_loopback_cable.py --interno` | Nada (loopback dentro del AD9361) | Camino digital TX→RX y USB en los dos sentidos |
| T04 | `t04_loopback_cable.py --atenuacion_db N --par tx1-rx1` (luego `tx2-rx2`) | TX → ≥ 30 dB → RX, misma placa | Cada TX emite; tono a +1 MHz, nivel sube 1 dB/dB con la ganancia TX |
| T05 | `t05_entre_placas.py --serial_a … --serial_b … --atenuacion_db N --ida_y_vuelta` | A.TX1 → ≥ 30 dB → B.RX1, luego al revés | Las placas se oyen entre sí; error de reloj relativo ≤ 2 ppm |
| T06 | `t06_bt200_lna.py --rx rx1` | Antena → BT-200 → RX1 | El bias-tee enciende el LNA y da ganancia (≥ 10 dB) |
| T07 | `t07_bt100_pa.py --atenuacion_db N` | TX1 → BT-100 → ≥ 40 dB → RX1 | El bias-tee enciende el BT-100 y da ganancia (≥ 8 dB) |

Ejemplo de una corrida completa de la placa A:

```bash
cd TESTEOS_INICIALES
PY=~/envs/SDR/bin/python
bladeRF-cli -p                                    # copiar el serial
$PY t01_identificar.py --serial <sA> --etiqueta A
$PY t02_rx_sin_antena.py --serial <sA> --etiqueta A --puertos "rx1=50ohm,rx2=50ohm,tx1=abierto,tx2=abierto"
$PY t03_rx_antena.py --serial <sA> --etiqueta A --comparar_puertos
$PY t04_loopback_cable.py --serial <sA> --etiqueta A --interno
$PY t04_loopback_cable.py --serial <sA> --etiqueta A --atenuacion_db 30 --par tx1-rx1
$PY t04_loopback_cable.py --serial <sA> --etiqueta A --atenuacion_db 30 --par tx2-rx2
```

Para los 30 dB con el kit: pads 20 + 10. Para 40 dB: 20 + 10 + 6 + 3 + 1.

## 5. Qué no cubren (y dónde está)

- Cifras de diseño: tasa compartida RX/TX, T_retune, fuga DC, aislamiento,
  emisión fuera de canal, USB con 2 RX + TX → MT-03 a MT-15
  (`claudedocs/protocolo_mediciones.md`).
- CFO/SFO y su deriva con método propio → MT-16. T05 solo da un vistazo.
- Piso calibrado de RX2 por ganancia para la IA → `IA/herramientas/calibrar_piso.py`.
- Recepción en TVWS con antena: necesita la discone/LPDA, no la tribanda.

**Sin verificar en hardware (13/12/2026):** `comun.py` escribe los enums de
libbladeRF de memoria (no está instalado `libbladerf-dev`) y los criterios
numéricos (≥ 10 dB, ≤ 3 dB entre puertos, etc.) son de sentido común, no de
una hoja técnica. Si T01 falla al abrir o configurar, sospechar primero de
`comun.py`. Corregir aquí lo que resulte mal con la primera placa.

## 6. Estado

| Test | Placa A (serial: —) | Placa B (serial: —) |
|---|---|---|
| T00 host (laptop) | ⏳ falta FPGA xA4 | — |
| T01 identificación | ⏳ | ⏳ |
| T02 RX sin antena | ⏳ | ⏳ |
| T03 RX con antena | ⏳ | ⏳ |
| T04 loopback interno | ⏳ | ⏳ |
| T04 loopback TX1→RX1 / TX2→RX2 | ⏳ | ⏳ |
| T05 entre placas (A↔B) | ⏳ | (mismo) |
| T06 BT-200 (2 unidades) | ⏳ | ⏳ |
| T07 BT-100 (2 unidades) | ⏳ | ⏳ |

Marcar ✅ / ❌ con fecha y el nombre del JSON de `resultados/`. Si un test
falla, anotar el síntoma aquí antes de seguir con el siguiente.

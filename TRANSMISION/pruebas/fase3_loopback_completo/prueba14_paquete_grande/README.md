# Prueba 14 — Paquete IP más grande que el slot TDD: fragmentación real

**Objetivo** (según el plan, actualizado): un PDU que no cabe en un slot
TDD (20 símbolos OFDM, `claudedocs/arquitectura_enlace_datos.md` §2.1) se
fragmenta vía `mac_frame.fragmentar()`/`reensamblar()` (§2.4: `seq_num`
como ID de PDU + bit MF en `frag_flags`), cada fragmento cabe en su slot,
y el PDU se reensambla bit-exacto en el receptor.

No requiere `tun0` ni `sudo`. Requiere el venv `~/envs/SDR`.

## Historia de esta prueba

La primera versión (21/08/2026) midió que un payload de 1400 bytes
(tamaño típico de `ping -s 1400`) necesitaba **50 símbolos OFDM** a BPSK R=1/2 (57 con el patrón de pilotos actual)
como un único frame MAC monolítico, y concluyó que no hacía falta
fragmentación — en ese momento no existía framing TDD, así que un frame
podía extenderse a cuantos símbolos hiciera falta sin chocar con nada.

Esa conclusión dejó de aplicar cuando se decidió el slot TDD de 20 símbolos
(`claudedocs/arquitectura_enlace_datos.md` §2.1): un frame de 50 símbolos
ocupa 2.5 slots, y sin canal fuera de banda (no hay LoRa en este diseño)
no hay forma de que un frame "se pase" al siguiente slot sin pisar la
dirección de transmisión contraria. Se decidió fragmentar (§2.4) y esta
prueba se rehizo para validar el escenario real.

## Cuánto cabe realmente en un símbolo OFDM y en un slot

```
payload de prueba: 1400 bytes
capacidad de un simbolo OFDM (peor caso, offset 0): 399 bits codificados
presupuesto de slot TDD: 20 simbolos (~2.08 ms a 6.144 MSPS), umbral de corte usado: 18 simbolos
max bytes de payload IP por fragmento (a 18 simbolos, BPSK R=1/2): 439
```

El máximo de bytes por fragmento se **calcula exacto** a partir de las
constantes reales de este codebase (`N_DATOS_POR_SIMBOLO_POR_OFFSET` de
`ofdm_symbol.py`, `PAD_BYTES` de `ccsds_fec.py`, y el overhead de 5 bytes
del header MAC), no copiado de la tabla aproximada de
`claudedocs/arquitectura_enlace_datos.md` §2.4 (esa tabla está "escalada
desde la medición", ~28 bytes/símbolo — una aproximación, no un cálculo
exacto):

```
coded_bits = (payload_bytes + MAC_OVERHEAD_BYTES + PAD_BYTES) * 16   (FEC R=1/2)
n_simbolos = ceil(coded_bits / 399)    (offset de pilotos de peor caso)
```

**Umbral de corte: 18 símbolos.** Es exactamente la zona de datos del
slot: n = 0 es el preámbulo y n = 1 la cabecera PHY (`README.md` raíz
§5.4, cerrado 10/12/2026). Hasta esa fecha se describía como "10 % de
margen bajo los 20"; con la estructura del slot ya no hay margen, y el
cálculo con el offset de peor caso (399 datos por símbolo) garantiza que
el fragmento entra en los 7198 bits codificados de n = 2..19.

## El hallazgo

```
[prueba14] payload de prueba: 1400 bytes
[prueba14] capacidad de un simbolo OFDM (peor caso, offset 0): 399 bits codificados
[prueba14] presupuesto de slot TDD: 20 simbolos (~2.08 ms a 6.144 MSPS), umbral de corte usado: 18 simbolos
[prueba14] max bytes de payload IP por fragmento (a 18 simbolos, BPSK R=1/2): 439
[OK] [contraste] frame monolitico de 1400B sigue ocupando 57 simbolos (>1 slot, como antes)
[OK] [contraste] frame monolitico sigue recuperando el payload bit-exacto (la capa OFDM no tiene limite propio)
[prueba14] 4 fragmentos generados para 1400B
[OK] se generó más de 1 fragmento (4)
[prueba14]   fragmento 0: 444B de frame MAC -> 18 simbolos OFDM (cabe en 20)
[prueba14]   fragmento 1: 444B de frame MAC -> 18 simbolos OFDM (cabe en 20)
[prueba14]   fragmento 2: 444B de frame MAC -> 18 simbolos OFDM (cabe en 20)
[prueba14]   fragmento 3: 88B de frame MAC -> 4 simbolos OFDM (cabe en 20)
[OK] los 4 fragmentos caben cada uno en <= 20 simbolos (1 slot TDD)
[OK] reensamblar() sobre los fragmentos recuperados por TX+RX == payload original, bit exacto

5/5 casos aprobados
```

El paquete de 1400 bytes se parte en 4 fragmentos vía
`mac_frame.fragmentar()` (máximo 439 bytes de payload por fragmento),
cada fragmento pasa por la cadena TX completa (FEC → MOD BPSK → OFDM) y
RX completa (OFDM → DEMOD → FEC → decapsulado) ya validada en las Pruebas
9-11, y `mac_frame.reensamblar()` reconstruye el payload original
**bit-exacto** a partir de los 4 fragmentos recuperados. Los 4 fragmentos
comparten `seq_num=42` (el mismo ID de PDU) y llevan MF=1 en los primeros
tres, MF=0 en el último.

Se mantiene, como caso de contraste/regresión, el escenario del frame
monolítico sin fragmentar: sigue siendo cierto que la capa OFDM en sí
(`dividir_en_simbolos_ofdm`) no impone ningún límite de tamaño — 57
símbolos consecutivos siguen funcionando bit-exacto en loopback puro. Pero
ese ya no es el criterio de éxito relevante: lo que importa ahora es que
cada fragmento individual respete el presupuesto del slot TDD.

Salida completa: [`test_output.txt`](test_output.txt).

## Estado: ✅ Aprobada

El sistema soporta paquetes más grandes que un slot TDD fragmentándolos
correctamente vía `mac_frame.fragmentar()`/`reensamblar()`, con cada
fragmento respetando el presupuesto de 20 símbolos OFDM del slot
(`claudedocs/arquitectura_enlace_datos.md` §2.1/§2.4). Sigue la Prueba 15
(throughput sostenido por modo de modulación/FEC) — la fragmentación en sí
no se mide ahí (Prueba 15 usa payloads más chicos, sin fragmentar), pero
comparte la misma cadena TX/RX ya reutilizada aquí.

**Nota de alcance:** esta prueba fragmenta y reensambla en un único
proceso (sin canal ni pérdida de fragmentos) — no valida qué pasa si un
fragmento completo se pierde en tránsito (no solo se corrompe). Per
`claudedocs/arquitectura_enlace_datos.md` §2.4, no hay ARQ/retransmisión
en este diseño: un fragmento corrupto (CRC inválido) descarta el PDU
completo, comportamiento que sí cubre la Prueba 4
(`fase1_unitarias/prueba04_mac_encap_decap/`, caso "fragmento corrupto en
reensamblar() lanza MACFrameError").

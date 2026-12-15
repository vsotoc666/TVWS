# Propuesta: esquema de transmisión half-duplex / full-duplex para el banco cableado (Fase 4a)

**Estado: PROPUESTA, no canónica.** Nada de esta carpeta está aplicado a los
docs canónicos ni al código. Si una cifra de aquí choca con un doc canónico
(tabla en `CLAUDE.md`), manda el canónico.

- **Versión vigente:** `esquema/ESPEC_v15.md`, confirmada por un verificador
  independiente en la ronda 12. Quedan 14 menores, que van en la v16; la v16
  quedó a medio escribir (los bloques `esquema/v16_*`, si existen, no están
  verificados).
- **Historial:** `esquema/ESPEC_v2.md` … `ESPEC_v14.md`. Cada versión trae su
  changelog al final.
- **Scripts y logs del proponente:** `esquema/` (simuladores FD/SIC, HARQ,
  cabecera, detector, Targeted Rendezvous, arneses de la CNN en solo lectura).
- **Evidencia de los verificadores:** `evidencia/verif2` … `verif16`, una
  carpeta por ronda.
- **Análisis previo del link budget y del FEC:** `analisis_previo/`.

## Decisiones tomadas (criterio: robustez del enlace antes que throughput)

- Control UL en #252/#253/#259 en la rejilla común, igual en campo y en banco
  (D-A). Cambia la regla de `CLAUDE.md`; pendiente de llevar a los canónicos.
- CP 1/4 también en el banco: el CP 1/8 se descartó (D-B).
- Gate de full-duplex por MCS: reemplaza el criterio de 90-110 dB de
  `ESQUEMA_POR_CABLE/README.md`.
- Toda ventana de silencio VS1 se hace con los TX de los dos nodos silenciados
  (opción S, v14).

## Pendiente

1. v16 con los 14 menores, y su verificación.
2. Llevar el esquema a los docs canónicos con `tvws-docs-proposer` /
   `tvws-docs-verifier`: README §5/§7, `claudedocs/arquitectura_enlace_datos.md`,
   `riesgos_arquitectura_transmision.md`, `protocolo_mediciones.md`,
   `ESQUEMA_POR_CABLE/README.md`, `CLAUDE.md`.
3. Migrar el código (§12.3 de la ESPEC) e implementar las Pruebas 17 y 18.
4. Pedido al chat de IA (§12.3 de la ESPEC): máscara de las emisiones propias,
   falta de monotonía de la CNN frente a fugas y tonos, y NTSC débil leído como
   libre por `modelos_v3`.

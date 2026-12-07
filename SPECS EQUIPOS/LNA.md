# Especificaciones Técnicas: LNA Nooelec LaNA

## Especificaciones Eléctricas
* Voltaje de alimentación: 3.3 V a 5.5 V (5 V típico)
* Consumo de corriente: 70 mA a 100 mA (85 mA típico)
* Opciones de alimentación: USB, Bias-Tee o pines de cabecera

## Especificaciones de Radiofrecuencia (RF)
* Rango de frecuencia operativa: 20 MHz a 4000 MHz
* Potencia de entrada máxima: 0 dBm (con el PA propio transmitiendo en el mismo mástil, este límite exige ≥ ~35 dB de aislamiento entre antenas; ver Problema 6b de `claudedocs/riesgos_arquitectura_transmision.md`)
* Potencia de salida a 1 dB de compresión (OP1dB): 13 dBm a 20 dBm (18 dBm típico)
* Ganancia a 1000 MHz (S21): +20 dB
* Figura de ruido a 1000 MHz (NF): 0.8 dB a 1.0 dB (0.9 dB típico)
* Temperatura de ruido: 59 K a 75 K (67 K típico)
* Impedancia del sistema: 50 Ohms

## Especificaciones Físicas
* Dimensiones: 80 mm x 30 mm x 20 mm (Largo x Ancho x Alto)
* Peso: 52 g
* Conectores: SMA Hembra (RF Input, RF Output) y puerto USB
* Construcción mecánica: Módulo encapsulado
**(v9, R9-5) Detector de contaminación por UL en las capturas de sensado (VS1 y VS2).** La v8 solo buscaba el preámbulo UL en la VS1 con el sincronizador del repo. El verificador midió que ese detector **no detecta** un UL contaminante a 0 dB (0/500) y detecta 172/500 a 5 dB y 500/500 a 10 dB, con 0/2000 falsas alarmas (`verif9/misc/pfa_*.txt`). Además, en una VS2 de 1 ms el preámbulo de un UL contaminante puede no estar en la ventana. Detector nuevo, sobre la captura de RX2 a 18.432 MSPS:

- **Desplazamiento digital.** Δ = f_activo − f_LO_RX: 0 en la VS1, ±3 MHz en una VS2 adyacente. La captura se multiplica por e^{−j2πΔt}, así el canal activo queda centrado en 0.
- **Rama de energía (la principal).**
  - La captura se parte en bloques de 0.25 ms.
  - En cada bloque se estima la PSD (Welch, 1024 puntos, 18 kHz de resolución) y se integra la potencia en |f| ≤ 2.6 MHz, sin |f| < 100 kHz (ahí cae la fuga DC del TX propio, R7-5).
  - La potencia se compara con el **piso calibrado con el TX habilitado en ceros** en esa geometría (lo mide MT-09, §14).
  - La captura queda contaminada si **algún** bloque supera el piso en más de **1.5 dB**.
- **Rama de preámbulo.** Desplazar por −Δ, diezmar ×3 a 6.144 MSPS y correr el sincronizador UL. Se mantiene como respaldo, pero no se le pide desempeño.
- **Decisión:** contaminada = energía OR preámbulo.
- **Validez: \|Δ\| ≤ 6.4 MHz.** La banda ocupada (±2.766 MHz) tiene que caber en la banda útil de la captura (±9.216 MHz menos la transición del filtro del AD9361). Con \|Δ\| > 6.4 MHz el UL queda en parte fuera de la captura o en la transición del filtro, y el detector no se aplica.
  - Esas capturas (VS2 a 2 o más canales del activo) se marcan **sin verificación de UL**.
  - Solo pueden aportar evidencia de **ocupación** (subir la probabilidad de un canal o dejarlo `pendiente_vs1`), nunca liberar ni confirmar un canal (requisito IA, §12.3).
  - No es una pérdida nueva: hoy un canal visto libre solo en VS2 ya queda `pendiente_vs1` hasta que lo confirma una VS1 (`SpectralOccupancyMap`, por defecto).
  - En la VS1 (Δ = 0) el detector siempre aplica.
- **Qué hace el Gateway con una detección:** en la VS1, lo de R8-4 (extensión y, si sigue, HD). En la VS2, descarta la captura entera (como en la v8) y no la reintenta en esa VS2.

Desempeño [V `ESQ/det9.py`, logs `ESQ/logs9/det_*.txt`]:

- Ruido más la fuga del TX propio (tono a 30 dB sobre el piso, en Δ, CFO de la SI 100 Hz).
- UL contaminante: slot UL completo de la ESQ, QPSK, CFO 0.12, con inicio aleatorio, de modo que cubre al menos ¼ de la ventana. La SNR se mide en la banda del canal.
- Error de calibración del piso uniforme ±0.5 dB por captura.
- 400 capturas sin UL y 100 con UL por punto.

| Geometría | Falsas alarmas | Pd, SNR −5 dB | Pd, −3 dB | Pd, 0 dB | Pd, +5 / +10 dB |
|---|---|---|---|---|---|
| VS1, Δ = 0, 4.17 ms | **0/400** | 38/100 | 92/100 | **100/100** | 100/100 |
| VS2, Δ = +3 MHz, 1 ms | **0/400** | 28/100 | 81/100 | **100/100** | 100/100 |
| VS2, Δ = −6 MHz, 1 ms | **0/400** | 27/100 | 88/100 | **100/100** | 100/100 |
| VS2, Δ = +6.4 MHz, 1 ms | **0/400** | 18/100 | 92/100 | **100/100** | 100/100 |

- La rama de energía detecta desde 0 dB, donde la de preámbulo no detecta nada. Un UL contaminante llega al Gateway con la SNR del enlace (≥ 25 dB en campo con el margen de MCS0, ~39 dB en el banco), así que Pd ≈ 1 con mucha holgura. El umbral de 1.5 dB deja 1 dB sobre el error de calibración simulado (±0.5 dB): con umbral 1.0 dB se vio 1/400 falsa alarma en la VS1.
- **Limitación del modelo:** mi rama de preámbulo combina el preámbulo del repo con el cuerpo del slot de la ESQ y no detectó nada salvo 9-12/100 a +10 dB en VS2. No la uso como evidencia: para esa rama vale la medición del verificador citada arriba. El desempeño exigido sale de la rama de energía.
- [S] El filtro analógico del AD9361 no está modelado. La cota \|Δ\| ≤ 6.4 MHz es de diseño, y MT-09 la confirma (§14).

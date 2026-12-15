# Accesorios recibidos con los bladeRF 2.0 micro xA4 (agregado 13/12/2026)

Llegaron con las dos placas: **4 antenas tribanda**, **2 BT-100**, **2 BT-200** y
2 cables USB 3.0. Datos de las páginas de producto de Nuand (leídas el
13/12/2026). Son páginas comerciales, no hojas técnicas: lo que no publican se
marca "no publicado" y no se completa de memoria. Los esquemáticos
(`nuand.com/bt100.pdf`, `nuand.com/bt200.pdf`) no se revisaron.

Ninguno de estos accesorios forma parte del diseño del enlace: el PA y el LNA
del enlace son otros (`PA.md`, `LNA.md`), y las antenas del enlace son la LPDA
y la discone. Se usan en los testeos iniciales (`TESTEOS_INICIALES/`).

## Antena tribanda (Nuand ANT-TRI)

Fuente: <https://www.nuand.com/product/tri-band-antenna/>

* Rango de frecuencia: **700-2600 MHz**. La página no dice cuáles son las tres bandas.
* Ganancia: 5 dBi (una sola cifra, sin desglose por banda).
* VSWR: ≤ 1.5. Conector: SMA macho. Antena de goma de 11", con articulación de 100°.
* **No cubre la banda TVWS (470-698 MHz)**: no sirve para el dataset real ni
  para medir la banda. Solo para pruebas de recepción en 700-2600 MHz (y, por
  fuerza de la señal, para ver emisoras locales fuertes fuera de su rango).

## BT-100 — amplificador de TX alimentado por bias-tee

Fuente: <https://www.nuand.com/product/bt-100/>

* MMIC: Mini-Circuits PHA-1H+ (rango del componente: 50 MHz-6 GHz; Nuand no
  publica un rango propio del BT-100).
* Ganancia típica: **+15.6 dB a 200 MHz**, **+10.7 dB a 2.4 GHz**. En 470-698 MHz,
  sin cifra publicada.
* P1dB, potencia de salida máxima y potencia de entrada máxima: **no publicados**
  ("High output IP3 point", sin número).
* Consumo: 200 mW. Se alimenta del bias-tee del puerto del bladeRF (tensión del
  bias-tee: 3.3 V, `SDR_ENLACE`). Nuand recomienda la fuente externa de 5 V del bladeRF.
* **Solo en puertos TX** ("can only be plugged into the TX ports").
* Qué pasa con el bias-tee apagado (si deja pasar la señal o la bloquea): no publicado.

## BT-200 — LNA de RX alimentado por bias-tee

Fuente: <https://www.nuand.com/product/bt-200/>

* MMIC: Mini-Circuits TSS-53LNB+ (rango del componente: **0.5-5 GHz**). El tramo
  470-500 MHz de la banda TVWS queda por debajo; 500-698 MHz, dentro.
* Ganancia típica: **+20.2 dB a 200 MHz**, **+16 dB a 2.4 GHz**.
* Figura de ruido: no publicada ("Ultra low Noise Figure").
* Potencia de entrada máxima: no publicada.
* Consumo: 300 mW, por el bias-tee del puerto. Fuente externa de 5 V recomendada.
* Con el bias-tee apagado queda en **bypass con ~4 dB de pérdida**.
* **Solo en puertos RX** ("can only be plugged into the RX ports").

## Reglas de uso que se derivan

* BT-100 → solo TX; BT-200 → solo RX. Nunca al revés.
* El BT-100 **no se conecta a una antena**: solo por cable a atenuadores. Con
  la cota de su ganancia (+20 dB) y los +6 dBm del bladeRF, la salida podría
  rondar +26 dBm si no comprime antes (P1dB no publicado); hacen falta ≥ 40 dB
  de atenuación y ganancia TX limitada para no superar −20 dBm en un RX
  (`claudedocs/protocolo_mediciones.md` §1.1).
* El bias-tee se enciende **solo** en el puerto que tiene el BT-xxx. Con un
  cable a otro puerto o a un atenuador, apagado (protocolo §1.1).

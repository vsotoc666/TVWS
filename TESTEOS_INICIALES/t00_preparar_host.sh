#!/usr/bin/env bash
# T00 — ¿El host está listo para los bladeRF? Solo lee: no instala ni flashea nada.
# Uso: bash t00_preparar_host.sh          (con o sin placas conectadas)
set -u
ok=0; falla=0
pasa()  { echo "  [PASA ] $*"; ok=$((ok+1)); }
mal()   { echo "  [FALLA] $*"; falla=$((falla+1)); }
aviso() { echo "  [AVISO] $*"; }

echo "== Software"
if command -v bladeRF-cli >/dev/null; then
  pasa "bladeRF-cli: $(bladeRF-cli --version 2>&1 | head -1)"
else
  mal "bladeRF-cli no instalado → sudo apt install bladerf"
fi
if ldconfig -p | grep -q libbladeRF.so.2; then pasa "libbladeRF.so.2 presente"; else mal "falta libbladerf2"; fi

# Imagen FPGA del xA4: libbladeRF la busca aquí para cargarla al abrir la placa.
rbf=""
for d in /usr/share/Nuand/bladeRF /usr/local/share/Nuand/bladeRF "$HOME/.config/Nuand/bladeRF" "$HOME/.Nuand/bladeRF"; do
  [ -f "$d/hostedxA4.rbf" ] && rbf="$d/hostedxA4.rbf"
done
if [ -n "$rbf" ]; then
  pasa "imagen FPGA xA4: $rbf ($(stat -c %s "$rbf") bytes)"
else
  mal "no hay hostedxA4.rbf → sudo apt install bladerf-fpga-hostedxa4 (descarga la imagen compatible con esta libbladeRF); ver README §2"
fi

PY="${PY:-$HOME/envs/SDR/bin/python}"
[ -x "$PY" ] || PY=python3
if "$PY" -c "import numpy, matplotlib" 2>/dev/null; then pasa "Python con numpy+matplotlib: $PY"; else mal "$PY sin numpy/matplotlib"; fi

echo "== Permisos USB"
reglas=$(find /etc/udev/rules.d /lib/udev/rules.d -name "*nuand-bladerf2*" 2>/dev/null | head -1)
if [ -n "$reglas" ]; then pasa "reglas udev del bladeRF 2.0: $reglas"; else mal "sin reglas udev de Nuand"; fi
if id -nG | grep -qw plugdev; then pasa "usuario en el grupo plugdev"; else aviso "usuario fuera de plugdev (las reglas de Nuand dan acceso por plugdev)"; fi

echo "== Placas conectadas"
lin=$(lsusb | grep -i -E "2cf0:5250|1d50:6066|nuand" || true)
if [ -z "$lin" ]; then
  aviso "no se ve ningún bladeRF en lsusb (normal si todavía no se enchufaron)"
else
  n=$(echo "$lin" | wc -l); pasa "$n bladeRF en lsusb"; echo "$lin" | sed 's/^/      /'
  # velocidad real del enlace: 5000M = USB 3 (MT-01, paso 1)
  for dev in /sys/bus/usb/devices/*; do
    [ -f "$dev/idVendor" ] || continue
    if [ "$(cat "$dev/idVendor")" = "2cf0" ]; then
      vel=$(cat "$dev/speed"); ser=$(cat "$dev/serial" 2>/dev/null || echo "?")
      if [ "$vel" = "5000" ] || [ "$vel" = "10000" ]; then pasa "serial $ser → ${vel}M (USB 3)"
      else mal "serial $ser → ${vel}M: no es USB 3. Cambiar puerto/cable, sin hub"; fi
    fi
  done
  echo "  bladeRF-cli -p:"; bladeRF-cli -p 2>&1 | sed 's/^/      /'
fi

echo; echo "T00: $ok pasan, $falla fallan"
[ "$falla" -eq 0 ]

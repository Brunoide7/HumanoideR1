#!/usr/bin/env bash
# Lista los topics DDS que hay en la red del robot (equivalente a `ros2 topic list`). Solo escucha.
# Uso:  ./listar_topics.sh enx7cc2c6437ca0 [segundos]      (con el entorno unitree-env activado)
#       ./listar_topics.sh enx7cc2c6437ca0 5 --completo    (detalle: tipos, QoS, quién publica)
IFACE="${1:?Uso: $0 <interfaz> [segundos] [--completo]}"
SEG="${2:-5}"
export CYCLONEDDS_URI="<General><Interfaces><NetworkInterface name=\"$IFACE\"/></Interfaces></General>"
echo "Escuchando el descubrimiento DDS en $IFACE durante ${SEG}s ..." >&2
SALIDA=$(cyclonedds ls -r "${SEG}s" --suppress-progress-bar --color none 2>/dev/null)
if [ "$3" = "--completo" ]; then
  echo "$SALIDA"
else
  echo "$SALIDA" | grep -oE '─ [^ ─│]+ ─' | tr -d '─ ' | sort -u
fi

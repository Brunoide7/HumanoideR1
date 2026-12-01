#!/usr/bin/env bash
# Teleoperación REAL con la Meta Quest 3S contra el simulador (por defecto) o el robot (--real).
#
#   bash sim/run_teleop.sh                 # sim: requiere run_sim.sh corriendo
#   bash sim/run_teleop.sh --hand          # seguimiento de manos en vez de controles
#   bash sim/run_teleop.sh --real --iface enp7s0 --img-ip 192.168.123.164   # robot real (ver README)
#
# Luego en la Quest (misma red Wi-Fi/LAN que esta PC) abrir la URL que se imprime abajo,
# aceptar el certificado (Avanzado -> Continuar), "Enter VR", y en la terminal apretar r.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${MAMBA_ROOT_PREFIX:-$HOME/micromamba}/envs/tv/bin/python"
ARM=R1_A7; INPUT=controller; SIM="--sim"; IMG_IP=127.0.0.1; IFACE=""; EXTRA=()
while [ $# -gt 0 ]; do
  case "$1" in
    --real) SIM=""; IMG_IP=192.168.123.164 ;;
    --hand) INPUT=hand ;;
    --a5) ARM=R1_A5 ;;
    --img-ip) IMG_IP="$2"; shift ;;
    --iface) IFACE="$2"; shift ;;
    *) EXTRA+=("$1") ;;
  esac; shift
done
IP=$(hostname -I | awk '{print $1}')
echo "================================================================"
echo " En la Quest abrí:  https://$IP:8012/?ws=wss://$IP:8012"
echo " Modo: ${SIM:-ROBOT REAL}  brazo=$ARM  entrada=$INPUT  imagen=$IMG_IP"
echo " Teclas en esta terminal: r = empezar a seguir, q = salir"
echo "================================================================"
cd "$ROOT/third_party/xr_teleoperate/teleop"
ARGS=(--arm "$ARM" --input-mode "$INPUT" --img-server-ip "$IMG_IP")
[ -n "$SIM" ] && ARGS+=("$SIM")
[ -n "$IFACE" ] && ARGS+=(--network-interface "$IFACE")
exec "$PY" -u teleop_hand_and_arm.py "${ARGS[@]}" "${EXTRA[@]}"

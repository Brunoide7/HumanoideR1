#!/usr/bin/env bash
# Envía a la Jetson del R1 (por Wi-Fi o por cable) solo lo necesario para correr O2 ahí, en ~/o2.
# No borra nada en la Jetson: pisa los archivos que manda y deja el resto (p. ej. resultados/).
#
# Uso (en la notebook, desde la carpeta del repo):
#   bash o2_brazos/jetson/enviar_a_jetson.sh               # Wi-Fi del robot: la Jetson es 10.42.0.1
#   bash o2_brazos/jetson/enviar_a_jetson.sh 192.168.123.164   # por cable
set -euo pipefail
IP="${1:-10.42.0.1}"
REPO="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO"
ARCHIVOS=(
  o2_brazos/alcanzar_poses.py o2_brazos/analizar_serie.py o2_brazos/poses_o2.yaml o2_brazos/README.md
  o2_brazos/jetson/instalar_jetson.sh o2_brazos/jetson/correr.sh o2_brazos/jetson/sesion.sh o2_brazos/jetson/README.md
  robot_real/r1_comun.py robot_real/ver_estado.py robot_real/modo_seguro.py robot_real/diagnostico_arm_sdk.py robot_real/estado_robot.py robot_real/quien_escucha.py robot_real/soltar_brazos.py
)
echo "Enviando a unitree@$IP:~/o2 ..."
tar czf - "${ARCHIVOS[@]}" | ssh "unitree@$IP" 'mkdir -p ~/o2 && tar xzf - -C ~/o2 && echo "   OK: $(ls ~/o2)"'
echo "Listo. Para instalar (una vez):"
echo "   ssh -t unitree@$IP 'bash ~/o2/o2_brazos/jetson/instalar_jetson.sh'"

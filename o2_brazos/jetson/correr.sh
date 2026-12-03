#!/usr/bin/env bash
# Corre un script de O2 en la Jetson con el entorno "o2", sin las variables que agrega el .bashrc
# (ROS Foxy, CycloneDDS de ROS, conda base), que rompen Python 3.10 y el DDS de unitree_sdk2py.
#
# Uso (en la Jetson), siempre con rutas relativas a ~/o2:
#   bash ~/o2/o2_brazos/jetson/correr.sh o2_brazos/alcanzar_poses.py --iface eth10 --solo-verificar
#   bash ~/o2/o2_brazos/jetson/correr.sh robot_real/ver_estado.py eth10
# La red de los motores, dentro de la Jetson, es la interfaz eth10 (192.168.123.164).
set -euo pipefail
O2="$(cd "$(dirname "$0")/../.." && pwd)"
PY="${O2_ENV:-$HOME/miniforge3/envs/o2}/bin/python"
[ -x "$PY" ] || { echo "Falta el entorno: bash $O2/o2_brazos/jetson/instalar_jetson.sh"; exit 1; }
[ $# -ge 1 ] || { sed -n 2,9p "$0"; exit 1; }
cd "$O2"
exec env -i HOME="$HOME" USER="${USER:-unitree}" TERM="${TERM:-xterm}" LANG=C.UTF-8 \
     PATH="/usr/local/bin:/usr/bin:/bin" "$PY" -u "$@"

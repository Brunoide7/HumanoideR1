#!/usr/bin/env bash
# Instala en la Jetson del R1 (PC2, aarch64, Ubuntu 20.04) lo necesario para correr alcanzar_poses.py
# SOLO en la carpeta del usuario: no toca el sistema, ROS, el .bashrc ni los entornos de otros.
#
#   - entorno conda "o2" dentro del miniforge3 que ya está en la Jetson (python 3.10, pinocchio 3.1,
#     casadi, CycloneDDS 0.10.x)
#   - cyclonedds (python) 0.10.2, compilado contra ese CycloneDDS (no hay paquete listo para ARM)
#   - xr_teleoperate y unitree_sdk2_python en las mismas versiones que la simulación, en ~/o2/third_party
#
# Uso (en la Jetson, después de enviar_a_jetson.sh):   bash ~/o2/o2_brazos/jetson/instalar_jetson.sh
# Se puede volver a correr: lo que ya está, lo saltea.
set -euo pipefail

O2="$(cd "$(dirname "$0")/../.." && pwd)"           # ~/o2
TP="$O2/third_party"
CONDA_DIR="${CONDA_DIR:-$HOME/miniforge3}"
ENV="${O2_ENV:-$CONDA_DIR/envs/o2}"
PY="$ENV/bin/python"
XR_COMMIT=7e5026e4732cf166bcd1210d7958a75575d5fc95     # los mismos que sim/setup_env.sh
SDK_COMMIT=814556d15970dd2ecf1c9984e845ca02ab07e206

# Sin las variables que agrega el .bashrc (ROS Foxy, CycloneDDS de ROS, conda base): rompen Python 3.10.
unset PYTHONPATH LD_LIBRARY_PATH CYCLONEDDS_URI CYCLONEDDS_HOME AMENT_PREFIX_PATH COLCON_PREFIX_PATH \
      ROS_DISTRO ROS_VERSION CONDA_PREFIX CONDA_DEFAULT_ENV
export PATH="/usr/local/bin:/usr/bin:/bin"

if [ -x "$CONDA_DIR/bin/mamba" ]; then CONDA="$CONDA_DIR/bin/mamba"
elif [ -x "$CONDA_DIR/bin/conda" ]; then CONDA="$CONDA_DIR/bin/conda"
elif [ -x "${MICROMAMBA:-}" ]; then CONDA="$MICROMAMBA"
else echo "No encontré conda en $CONDA_DIR"; exit 1; fi

echo "== 1/4 entorno $ENV"
if [ ! -x "$PY" ]; then
  "$CONDA" create -y -p "$ENV" -c conda-forge --override-channels \
      python=3.10 pinocchio=3.1.0 numpy=1.26.4 casadi "cyclonedds>=0.10,<0.11" \
      pyyaml matplotlib pyzmq tornado pillow c-compiler tmux
else
  echo "   ya existe"
  # tmux (para o2.sh) va en el entorno: el apt de la Jetson tiene dependencias rotas de fábrica
  [ -x "$ENV/bin/tmux" ] || "$CONDA" install -y -p "$ENV" -c conda-forge --override-channels tmux
fi
PIP=("$PY" -m pip)

echo "== 2/4 repos de Unitree en $TP"
mkdir -p "$TP"; cd "$TP"
[ -d xr_teleoperate ] || git clone https://github.com/unitreerobotics/xr_teleoperate.git
git -C xr_teleoperate fetch -q --depth 1 origin "$XR_COMMIT" 2>/dev/null || true
git -C xr_teleoperate checkout -q "$XR_COMMIT"
[ -d unitree_sdk2_python ] || git clone https://github.com/unitreerobotics/unitree_sdk2_python.git
git -C unitree_sdk2_python fetch -q --depth 1 origin "$SDK_COMMIT" 2>/dev/null || true
git -C unitree_sdk2_python checkout -q "$SDK_COMMIT"

echo "== 3/4 paquetes pip (cyclonedds se compila: tarda unos minutos)"
if ! "$PY" -c "import cyclonedds" 2>/dev/null; then
  CYCLONEDDS_HOME="$ENV" CMAKE_PREFIX_PATH="$ENV" "${PIP[@]}" install --no-binary cyclonedds "cyclonedds==0.10.2"
fi
"${PIP[@]}" install -q --no-deps -e "$TP/unitree_sdk2_python"
"${PIP[@]}" install -q "logging-mp==0.2.5" rich "u-msgpack-python" "pyngrok" ipython
"${PIP[@]}" install -q --no-deps "meshcat==0.3.2"

echo "== 4/4 prueba"
cd "$TP/xr_teleoperate/teleop"
"$PY" - <<'EOF'
import sys
sys.path[:0] = [".", ".."]
import numpy, pinocchio, casadi, yaml, cyclonedds, unitree_sdk2py
from unitree_sdk2py.core.channel import ChannelFactoryInitialize
from teleop.robot_control.robot_arm import R1_A5_ArmController
from teleop.robot_control.robot_arm_ik import R1_A5_ArmIK
print("imports OK · python", sys.version.split()[0], "· pinocchio", pinocchio.__version__, "· numpy", numpy.__version__)
EOF
echo
echo "Listo. Probá (no mueve nada):"
echo "   bash ~/o2/o2_brazos/jetson/correr.sh o2_brazos/alcanzar_poses.py --iface eth10 --solo-verificar"

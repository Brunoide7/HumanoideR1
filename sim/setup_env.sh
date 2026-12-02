#!/usr/bin/env bash
# Instala TODO lo necesario para teleoperar el R1 (sim o real) en Ubuntu 22.04/24.04, sin sudo.
# Uso:  bash sim/setup_env.sh        (desde la raíz del repo Humanoide_R1)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TP="$ROOT/third_party"
export MAMBA_ROOT_PREFIX="${MAMBA_ROOT_PREFIX:-$HOME/micromamba}"
MM="$HOME/.local/bin/micromamba"
PY="$MAMBA_ROOT_PREFIX/envs/tv/bin/python"

# Commits probados (2026-11-30)
XR_COMMIT=7e5026e4732cf166bcd1210d7958a75575d5fc95
SDK_COMMIT=814556d15970dd2ecf1c9984e845ca02ab07e206

echo "== 1/5 micromamba"
if [ ! -x "$MM" ]; then
  mkdir -p "$HOME/.local/bin"
  # Fuente oficial; si falla (red o proxy), el binario publicado en GitHub.
  if ! curl -Ls https://micro.mamba.pm/api/micromamba/linux-64/latest | tar -xj -C "$HOME/.local" bin/micromamba 2>/dev/null; then
    echo "   micro.mamba.pm no respondió: bajando micromamba desde GitHub"
    curl -fsSL -o "$MM" https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-linux-64
    chmod +x "$MM"
  fi
fi

echo "== 2/5 repos de Unitree"
mkdir -p "$TP"; cd "$TP"
[ -d xr_teleoperate ] || git clone https://github.com/unitreerobotics/xr_teleoperate.git
git -C xr_teleoperate fetch -q --depth 1 origin "$XR_COMMIT" 2>/dev/null || true
git -C xr_teleoperate checkout -q "$XR_COMMIT"
git -C xr_teleoperate submodule update --init --depth 1
[ -d unitree_sdk2_python ] || git clone https://github.com/unitreerobotics/unitree_sdk2_python.git
git -C unitree_sdk2_python fetch -q --depth 1 origin "$SDK_COMMIT" 2>/dev/null || true
git -C unitree_sdk2_python checkout -q "$SDK_COMMIT"

echo "== 3/5 entorno conda 'tv' (python 3.10 + pinocchio 3.1 con casadi + libjpeg-turbo)"
if [ ! -x "$PY" ]; then
  "$MM" create -y -n tv -c conda-forge python=3.10 pinocchio=3.1.0 numpy=1.26.4 casadi libjpeg-turbo
fi

echo "== 4/5 paquetes pip"
PIP="$MAMBA_ROOT_PREFIX/envs/tv/bin/pip"
"$PIP" install -q -e "$TP/xr_teleoperate/teleop/teleimager[server]" \
                  -e "$TP/xr_teleoperate/teleop/televuer" \
                  -e "$TP/unitree_sdk2_python"
"$PIP" install -q -r "$TP/xr_teleoperate/requirements.txt" mujoco "vuer[all]==0.0.60" "params_proto<3" "numpy==1.26.4"
"$PY" -c "import mujoco, pinocchio.casadi, unitree_sdk2py, teleimager.server, televuer; print('imports OK, mujoco', mujoco.__version__)"

echo "== 5/5 certificado HTTPS para el casco (incluye la IP actual de esta PC)"
CERTDIR="$HOME/.config/xr_teleoperate"; mkdir -p "$CERTDIR"
SAN="DNS:localhost,IP:127.0.0.1"
for ip in $(hostname -I); do [[ "$ip" == *.* ]] && SAN="$SAN,IP:$ip"; done
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout "$CERTDIR/key.pem" -out "$CERTDIR/cert.pem" \
  -subj "/CN=r1-teleop" -addext "subjectAltName=$SAN" 2>/dev/null
echo "   cert: $CERTDIR/cert.pem  ($SAN)"
echo
echo "Listo. Probá:  bash sim/run_fake_demo.sh"

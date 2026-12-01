#!/usr/bin/env bash
# Demo SIN casco: simulador + xr_teleoperate oficial con un casco simulado (fake_xr.py).
# Abre la ventana de MuJoCo (robot) y la ventana "Vista del casco" (lo que vería la Quest).
#   bash sim/run_fake_demo.sh [reach|wave|idle]
set -euo pipefail
cd "$(dirname "$0")"
PY="${MAMBA_ROOT_PREFIX:-$HOME/micromamba}/envs/tv/bin/python"
SCRIPT="${1:-reach}"
"$PY" -u r1_sim.py & SIM_PID=$!
trap 'kill $SIM_PID 2>/dev/null' EXIT
sleep 5
"$PY" -u fake_xr.py --script "$SCRIPT" -- --arm R1_A7 --sim --img-server-ip 127.0.0.1 --input-mode controller --headless

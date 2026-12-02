#!/usr/bin/env bash
# Demo SIN casco: simulador + xr_teleoperate oficial con un casco simulado (fake_xr.py).
# Abre la ventana de MuJoCo (robot) y la ventana "Vista del casco" (lo que vería la Quest).
#   bash sim/run_fake_demo.sh [reach|wave|idle] [--a5]      (--a5 = brazos de 5 GdL, como nuestro R1)
set -euo pipefail
cd "$(dirname "$0")"
PY="${MAMBA_ROOT_PREFIX:-$HOME/micromamba}/envs/tv/bin/python"
SCRIPT=reach; ARM=A7
for a in "$@"; do
  case "$a" in
    --a5) ARM=A5 ;;
    --a7) ARM=A7 ;;
    *) SCRIPT="$a" ;;
  esac
done
"$PY" -u r1_sim.py --arm "$ARM" & SIM_PID=$!
trap 'kill $SIM_PID 2>/dev/null' EXIT
sleep 5
"$PY" -u fake_xr.py --script "$SCRIPT" -- --arm "R1_$ARM" --sim --img-server-ip 127.0.0.1 --input-mode controller --headless

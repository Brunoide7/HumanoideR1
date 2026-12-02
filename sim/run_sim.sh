#!/usr/bin/env bash
# Simulador del R1 (ventana MuJoCo + cámara de cabeza por teleimager + DDS dominio 1).
# Extra args van a r1_sim.py, p.ej.:  bash sim/run_sim.sh --preview   (ventana con lo que ve el robot)
cd "$(dirname "$0")"
# Nuestro R1 es A5:  bash sim/run_sim.sh --arm A5
exec "${MAMBA_ROOT_PREFIX:-$HOME/micromamba}/envs/tv/bin/python" -u r1_sim.py "$@"

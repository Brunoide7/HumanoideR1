#!/usr/bin/env bash
# Lo que corre dentro de la sesión tmux "o2" (lo lanza o2.sh iniciar). Corre alcanzar_poses.py y, si en
# motion mode el programa termina mal (error, kill -9), devuelve los brazos a Unitree: Unitree no tiene
# timeout y, si no, los brazos quedan congelados en el último comando (prueba B2 del 4/12).
CORRER="bash $HOME/o2/o2_brazos/jetson/correr.sh"
$CORRER o2_brazos/alcanzar_poses.py "$@"
rc=$?
echo
if [ $rc -ne 0 ] && [[ " $* " == *" --motion "* ]]; then
  echo "!!! El programa terminó mal (código $rc): devolviendo los brazos a Unitree ..."
  iface=eth10; extra=(); prev=""
  for x in "$@"; do
    [ "$prev" = --iface ] && iface="$x"
    [ "$prev" = --sim-iface ] && iface="$x"
    [ "$x" = --sim ] && { iface=lo; extra=(--dominio 1); }   # (para probar contra el simulador)
    prev="$x"
  done
  $CORRER robot_real/soltar_brazos.py "$iface" "${extra[@]}"
fi
echo "== programa terminado =="

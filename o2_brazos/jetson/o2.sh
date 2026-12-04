#!/usr/bin/env bash
# Lanzador de O2 desde la notebook: el programa corre EN LA JETSON, dentro de una sesión tmux "o2".
# Si se corta el Wi-Fi (o se cierra la notebook), el programa sigue corriendo en la Jetson: termina su
# secuencia o se detiene de forma segura. La parada física sigue siendo el control remoto.
#
# Uso (en la notebook, desde la carpeta del repo):
#   bash o2_brazos/jetson/o2.sh verificar                     # resuelve las poses, no mueve nada
#   bash o2_brazos/jetson/o2.sh motores                       # estado de los motores en vivo (Ctrl+C sale)
#   bash o2_brazos/jetson/o2.sh diagnostico                   # por qué no obedece arm_sdk (solo lee)
#   bash o2_brazos/jetson/o2.sh robot [ver|damp|stance|locomocion] # estado de Unitree y botones del control; cambiarlo
#   bash o2_brazos/jetson/o2.sh quien [--todos]               # qué programas leen/escriben cada topic (solo escucha)
#   bash o2_brazos/jetson/o2.sh soltar                        # devuelve los brazos a Unitree si quedaron tomados
#   bash o2_brazos/jetson/o2.sh analizar                      # qué articulación no siguió en la última corrida
#   bash o2_brazos/jetson/o2.sh iniciar --motion --vel 0.2    # arranca alcanzar_poses.py con esas opciones
#   bash o2_brazos/jetson/o2.sh pausa | continuar | parar     # = teclas p / c / x
#   bash o2_brazos/jetson/o2.sh enter                         # Enter (después de una PARADA)
#   bash o2_brazos/jetson/o2.sh ver                           # mirar la sesión (salir sin cortar: Ctrl+b y después d)
#   bash o2_brazos/jetson/o2.sh log                           # últimas líneas
#   bash o2_brazos/jetson/o2.sh terminar                      # cierra la sesión (solo si el programa ya terminó)
# La IP de la Jetson se cambia con O2_IP (por defecto 192.168.123.164, que responde por cable y por Wi-Fi):
#   O2_IP=10.42.0.1 bash o2_brazos/jetson/o2.sh log
set -euo pipefail
IP="${O2_IP:-192.168.123.164}"
SES=o2
# tmux del entorno o2 (el apt de la Jetson tiene dependencias rotas de fábrica; no lo tocamos)
TM='$([ -x ~/miniforge3/envs/o2/bin/tmux ] && echo ~/miniforge3/envs/o2/bin/tmux || echo tmux)'
LOG='~/o2/o2_brazos/jetson/o2.log'
CORRER='bash ~/o2/o2_brazos/jetson/correr.sh'
IFACE="${O2_IFACE_ARG:---iface eth10}"   # (para probar contra el simulador: O2_IFACE_ARG=--sim)

if [ "${O2_LOCAL:-}" = 1 ]; then          # para probar el lanzador en la misma máquina
  remoto() { bash -c "$1"; }
  remoto_tty() { bash -c "$1"; }
else
  remoto() { ssh -o ConnectTimeout=5 "unitree@$IP" "$1"; }
  remoto_tty() { ssh -t -o ConnectTimeout=5 "unitree@$IP" "$1"; }
fi

corriendo() { remoto "$TM has-session -t $SES 2>/dev/null && $TM list-panes -t $SES -F '#{pane_dead}' | grep -q 0"; }
existe() { remoto "$TM has-session -t $SES 2>/dev/null"; }
teclas() { existe || { echo "No hay ningún programa corriendo en la Jetson."; exit 1; }; remoto "$TM send-keys -t $SES $*"; }

# confirmar <texto en el log> <nombre>: avisa si el programa no acusó recibo en 3 s
confirmar() {
  local antes; antes=$(remoto "grep -c '$1' $LOG" || true)
  for _ in 1 2 3 4 5 6; do
    sleep 0.5
    [ "$(remoto "grep -c '$1' $LOG" || true)" != "$antes" ] && { echo "$2: recibido por el programa"; return 0; }
  done
  if remoto "grep -q 'teclas:' $LOG"; then echo "!!! $2 enviado pero SIN confirmar. Si es urgente: control remoto."
  else echo "!!! El programa todavía está arrancando: $2 queda en espera y se aplica apenas arranque. Si es urgente: control remoto."; fi
}

orden="${1:-}"; shift || true
case "$orden" in
  verificar)
    remoto_tty "$CORRER o2_brazos/alcanzar_poses.py $IFACE --solo-verificar $*" ;;
  motores)
    remoto_tty "$CORRER robot_real/ver_estado.py eth10 $*" ;;
  diagnostico)
    if corriendo; then echo "Primero cerrá el programa que está corriendo (parar / terminar)."; exit 1; fi
    remoto "$CORRER robot_real/diagnostico_arm_sdk.py eth10 $*" ;;
  analizar)
    remoto "$CORRER o2_brazos/analizar_serie.py $*" ;;
  soltar)
    if corriendo; then echo "El programa sigue corriendo: usá parar (y enter si lo pide)."; exit 1; fi
    remoto "$CORRER robot_real/soltar_brazos.py eth10 $*" ;;
  quien)
    remoto "$CORRER robot_real/quien_escucha.py eth10 $*" ;;
  robot)
    sub="${1:-ver}"
    if [ "$sub" != ver ]; then
      if corriendo; then echo "Primero cerrá el programa que está corriendo (parar / terminar)."; exit 1; fi
      echo "Se va a pasar el robot a: $sub"
      [ "$sub" = stance ] && echo "  El robot se pone FIRME (piernas y brazos). Primero pasa por damping."
      [ "$sub" = locomocion ] && echo "  Piernas ACTIVAS manteniendo el equilibrio (colgado puede moverlas). Palancas sin tocar."
      echo "  ¿Robot colgado, grúa lista, alguien con el control remoto, sin otra tarea?"
      read -r -p "  Escribí SI para continuar: " r
      [ "$r" = "SI" ] || { echo "Cancelado."; exit 1; }
      remoto "$CORRER robot_real/estado_robot.py eth10 $sub --si"
    else
      remoto_tty "$CORRER robot_real/estado_robot.py eth10 ver ${2:-}"
    fi ;;
  iniciar)
    remoto "command -v $TM >/dev/null" || { echo "Falta tmux en la Jetson: bash ~/o2/o2_brazos/jetson/instalar_jetson.sh"; exit 1; }
    if corriendo; then
      echo "Ya hay un programa corriendo en la Jetson (sesión '$SES'). Miralo con: bash $0 ver"; exit 1
    fi
    echo "Se va a mover el robot desde la Jetson con: alcanzar_poses.py $IFACE $*"
    echo "  ¿Robot colgado (o como indique la prueba)?  ¿Alguien con el control remoto, sin otra tarea?"
    echo "  ¿Nadie más mandando motores (otra notebook, otro programa)?"
    read -r -p "  Escribí SI para continuar: " r
    [ "$r" = "SI" ] || { echo "Cancelado."; exit 1; }
    args=""; for x in "$@"; do args+=" $(printf '%q' "$x")"; done
    remoto "$TM kill-session -t $SES 2>/dev/null; : > $LOG
      $TM new-session -d -s $SES -x 160 -y 50 \"bash ~/o2/o2_brazos/jetson/sesion.sh $IFACE$args\"
      $TM set-option -t $SES remain-on-exit on >/dev/null
      $TM pipe-pane -t $SES -o 'cat >> $LOG'"
    # el script pregunta SI antes de tomar el robot: se lo damos (ya se confirmó acá)
    for _ in $(seq 60); do
      sleep 1
      if remoto "grep -q 'Escribí SI' $LOG"; then remoto "$TM send-keys -t $SES SI Enter"; break; fi
      remoto "grep -qE 'Traceback|Error|Cancelado|Secuencia|Sosteniendo' $LOG" && break
    done
    # esperar a que el programa atienda órdenes (antes, una orden queda en espera hasta que arranque)
    listo=0
    for _ in $(seq 60); do
      if remoto "grep -q 'teclas:' $LOG"; then listo=1; break; fi
      remoto "grep -qE 'Traceback|Cancelado|programa terminado' $LOG" && break
      sleep 1
    done
    remoto "tail -n 15 $LOG"; echo
    if [ $listo = 1 ]; then echo ">>> Listo: el programa atiende órdenes (pausa / continuar / parar / enter / log / ver)."
    else echo ">>> El programa no llegó a atender órdenes: mirá el log. Si hace falta, damping con el control remoto."; fi ;;
  pausa)     teclas p; confirmar "PAUSA:" "pausa" ;;
  continuar) teclas c; confirmar "continuando" "continuar" ;;
  parar)     teclas x; confirmar "!!! PARADA" "PARADA"; remoto "tail -n 6 $LOG" ;;
  enter)     teclas Enter; echo "Enter enviado" ;;
  si)        teclas SI Enter; echo "SI enviado" ;;
  log)       remoto "tail -n ${1:-25} $LOG" ;;
  ver)       remoto_tty "$TM attach -t $SES" ;;
  terminar)
    if corriendo; then echo "El programa sigue corriendo: primero 'parar' (y 'enter' si lo pide)."; exit 1; fi
    remoto "$TM kill-session -t $SES 2>/dev/null"; echo "sesión cerrada" ;;
  *) sed -n 2,22p "$0"; exit 1 ;;
esac

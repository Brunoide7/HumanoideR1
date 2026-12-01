#!/usr/bin/env bash
# Respaldo del R1 a la notebook, para estudiarlo en casa. SOLO LEE: no modifica nada en el robot.
#
# Copia de la Jetson (PC2): info del sistema (JetPack, CPU/GPU, disco, red, servicios, procesos,
# paquetes Python/apt, Docker, ROS), listado completo de archivos, el home del usuario (código,
# scripts, configs; sin cachés ni archivos grandes) y las configs de Unitree (/unitree, /opt/unitree).
# Además, desde la notebook: los topics DDS y una grabación de 10 s de rt/lowstate.
#
# Uso (con el entorno unitree-env activado y el perfil de red R1 activo):
#   ~/humanoider1/robot_real/respaldo_jetson.sh enx7cc2c6437ca0
#   ~/humanoider1/robot_real/respaldo_jetson.sh enx7cc2c6437ca0 unitree@192.168.123.164 100
# Argumentos: interfaz  [usuario@ip de la Jetson]  [tamaño máx. por archivo en MB, por defecto 50]
set -u
IFACE="${1:?Uso: $0 <interfaz> [usuario@ip] [max_MB]}"
DEST_SSH="${2:-unitree@192.168.123.164}"
MAX_MB="${3:-50}"
AQUI="$(cd "$(dirname "$0")" && pwd)"
OUT="$HOME/r1_respaldo/$(date +%Y%m%d_%H%M)"
mkdir -p "$OUT"/{info,listados,archivos,dds}
LOG="$OUT/respaldo.log"
exec > >(tee -a "$LOG") 2>&1

echo "== Respaldo del R1 → $OUT"

# Una sola conexión SSH reutilizada (pide la clave una vez).
SOCK="/tmp/r1_ssh_$$"
SSH=(ssh -o ControlMaster=auto -o ControlPath="$SOCK" -o ControlPersist=600 -o ConnectTimeout=8 "$DEST_SSH")
trap 'ssh -o ControlPath="$SOCK" -O exit "$DEST_SSH" 2>/dev/null' EXIT

echo "== 1/5 Conectando a $DEST_SSH ..."
if ! "${SSH[@]}" true; then
  echo "No se pudo conectar por SSH. ¿ping 192.168.123.164 responde? ¿usuario/clave?"
  exit 1
fi

echo "== 2/5 Información del sistema"
"${SSH[@]}" 'bash -s' > "$OUT/info/sistema.txt" 2>&1 <<'REMOTO'
s() { echo; echo "################ $1"; shift; eval "$@" 2>&1 || true; }
s "fecha / host"          'date; hostname; uptime'
s "SO"                    'cat /etc/os-release; uname -a'
s "Jetson / L4T"          'cat /etc/nv_tegra_release; dpkg -l | grep -E "nvidia-jetpack|nvidia-l4t-core" | head'
s "CPU / RAM / GPU"       'lscpu | head -20; free -h; cat /proc/device-tree/model; echo; ls /usr/local | grep -i cuda; nvcc --version'
s "disco"                 'df -h; lsblk'
s "red"                   'ip -br addr; ip route; cat /etc/hosts; ls /etc/netplan /etc/NetworkManager/system-connections 2>/dev/null'
s "usuarios"              'id; ls -la /home'
s "servicios activos"     'systemctl list-units --type=service --state=running --no-pager'
s "servicios habilitados" 'systemctl list-unit-files --state=enabled --no-pager'
s "servicios unitree"     'ls -la /etc/systemd/system /lib/systemd/system | grep -i -E "unitree|robot|dds|ros"; for f in $(ls /etc/systemd/system/*.service 2>/dev/null | grep -i -E "unitree|robot|ros|dds"); do echo "--- $f"; cat "$f"; done'
s "procesos"              'ps auxf --width 250'
s "puertos abiertos"      'ss -tulpn'
s "crontab / autostart"   'crontab -l; ls -la ~/.config/autostart /etc/xdg/autostart; cat /etc/rc.local'
s "python"                'which -a python3; python3 --version; python3 -m pip list'
s "conda / venvs"         'ls ~/miniconda3/envs ~/anaconda3/envs ~/miniforge3/envs ~/.virtualenvs 2>/dev/null; which conda'
s "ROS"                   'ls /opt/ros; env | grep -i ros'
s "docker"                'docker ps -a; docker images'
s "paquetes apt"          'dpkg -l | grep -i -E "unitree|ros-|cyclone|realsense|livox|nvidia|tensorrt|opencv"'
s "cámaras / USB"         'ls -la /dev/video* /dev/ttyUSB* /dev/ttyACM*; lsusb; v4l2-ctl --list-devices'
s "variables de entorno"  'env | grep -v -i -E "pass|token|key|secret" | sort'
s "bashrc"                'cat ~/.bashrc'
REMOTO
echo "   ok ($(wc -l < "$OUT/info/sistema.txt") líneas)"

echo "== 3/5 Listado completo de archivos (con tamaños)"
for d in '~' /unitree /opt/unitree; do
  nombre=$(echo "$d" | tr '/~' '_h')
  "${SSH[@]}" "find $d -xdev -maxdepth 8 -printf '%10s  %TY-%Tm-%Td  %p\n' 2>/dev/null | sort -k3" > "$OUT/listados/archivos${nombre}.txt"
  echo "   $d: $(wc -l < "$OUT/listados/archivos${nombre}.txt") entradas"
done

"${SSH[@]}" "find /opt -xdev -maxdepth 3 2>/dev/null | sort" > "$OUT/listados/opt_resumen.txt"
echo "== 4/5 Copiando archivos (máx. ${MAX_MB} MB c/u, sin cachés)"
FILTRO="-type f -size -${MAX_MB}M ! -path '*/.cache/*' ! -path '*/__pycache__/*' ! -path '*/.local/lib/*' \
  ! -path '*/node_modules/*' ! -path '*/.ros/log/*' ! -path '*/miniconda3/*' ! -path '*/anaconda3/*' \
  ! -path '*/miniforge3/*' ! -path '*/site-packages/*' ! -path '*/.mozilla/*' ! -path '*/.config/google-chrome/*' \
  ! -path '*/.vscode-server/*' ! -path '*/snap/*' ! -name '*.o' ! -name '*.pyc'"
TOTAL=$("${SSH[@]}" "cd ~ && find . $FILTRO -printf '%s\n' 2>/dev/null | awk '{s+=\$1} END {printf \"%.0f\", s/1048576}'")
echo "   home: ~${TOTAL} MB a copiar"
if [ "${TOTAL:-0}" -gt 3000 ]; then
  read -r -p "   Son más de 3 GB. ¿Copiar igual? [s/N] " r
  [ "$r" = "s" ] || { echo "   Home omitido (bajá max_MB, p. ej. 10)."; SALTAR_HOME=1; }
fi
if [ -z "${SALTAR_HOME:-}" ]; then
  mkdir -p "$OUT/archivos/home"
  "${SSH[@]}" "cd ~ && find . $FILTRO -print0 2>/dev/null | tar --null -T - -czf - 2>/dev/null" \
    | tar -xzf - -C "$OUT/archivos/home" && echo "   home copiado"
fi
for d in /unitree /opt/unitree; do
  if "${SSH[@]}" "test -d $d"; then
    mkdir -p "$OUT/archivos$d"
    "${SSH[@]}" "cd $d && find . -type f -size -5M \\( -name '*.json' -o -name '*.yaml' -o -name '*.yml' -o -name '*.xml' \
      -o -name '*.sh' -o -name '*.py' -o -name '*.conf' -o -name '*.cfg' -o -name '*.ini' -o -name '*.txt' -o -name '*.md' \
      -o -name '*.launch*' -o -name '*.service' \\) -print0 2>/dev/null | tar --null -T - -czf - 2>/dev/null" \
      | tar -xzf - -C "$OUT/archivos$d" && echo "   $d: configs copiadas"
  fi
done

echo "== 5/5 DDS desde la notebook ($IFACE)"
if command -v cyclonedds >/dev/null && ip -br addr show "$IFACE" 2>/dev/null | grep -q 192.168.123; then
  "$AQUI/listar_topics.sh" "$IFACE" 8 --completo > "$OUT/dds/topics_completo.txt" 2>/dev/null
  "$AQUI/listar_topics.sh" "$IFACE" 5 > "$OUT/dds/topics.txt" 2>/dev/null
  echo "   topics: $(wc -l < "$OUT/dds/topics.txt")"
  python3 "$AQUI/grabar_estado.py" "$IFACE" --segundos 10 --salida "$OUT/dds/lowstate_10s.csv" || true
else
  echo "   Omitido: activá el entorno (source ~/unitree-env/bin/activate) y el perfil R1."
fi

echo
echo "== Listo: $OUT ($(du -sh "$OUT" | cut -f1))"
echo "   info/sistema.txt     → qué es y qué corre en la Jetson"
echo "   listados/            → TODOS los archivos (aunque no se hayan copiado)"
echo "   archivos/            → copia del home y configs de Unitree"
echo "   dds/                 → topics y 10 s de estado del robot"

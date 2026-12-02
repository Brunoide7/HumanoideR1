#!/usr/bin/env bash
# Copia el trabajo de O2 (brazos y torso) al repo de GitLab del equipo, SIN hacer commit.
#
# Uso (desde este repo, el de GitHub):
#   bash paquete_gitlab/copiar_a_gitlab.sh ~/humanoide                # en la rama actual de destino
#   bash paquete_gitlab/copiar_a_gitlab.sh ~/humanoide --rama o2-brazos   # crea esa rama antes de copiar
#
# Qué hace:
#   - o2_brazos/ y robot_real/ (solo 3 herramientas): los copia.
#   - sim/: si el destino no tiene sim/, copia la carpeta entera. Si la tiene, por cada archivo
#     que modificamos compara con la versión original del equipo:
#       igual al original  -> lo reemplaza por el nuestro
#       igual al nuestro   -> no hace nada
#       otro contenido     -> NO lo toca: deja un parche en ~/parches_o2/ para aplicarlo a mano
#   - .gitignore: agrega las líneas que falten.
#   - Muestra git status. El add y el commit los hacés vos.
set -euo pipefail

ORIGEN="$(cd "$(dirname "$0")/.." && pwd)"
DESTINO="${1:-}"
RAMA=""
if [ "${2:-}" = "--rama" ]; then RAMA="${3:?falta el nombre de la rama}"; fi

if [ -z "$DESTINO" ] || [ ! -d "$DESTINO/.git" ]; then
  echo "Uso: bash paquete_gitlab/copiar_a_gitlab.sh <carpeta del repo de GitLab> [--rama <nombre>]"
  echo "     (la carpeta tiene que ser un repo git, p. ej. ~/humanoide)"
  exit 1
fi
DESTINO="$(cd "$DESTINO" && pwd)"
[ "$DESTINO" = "$ORIGEN" ] && { echo "El destino es este mismo repo."; exit 1; }

echo "Origen : $ORIGEN"
echo "Destino: $DESTINO"

if [ -n "$RAMA" ]; then
  if git -C "$DESTINO" show-ref --verify --quiet "refs/heads/$RAMA"; then
    git -C "$DESTINO" switch "$RAMA"
  else
    git -C "$DESTINO" switch -c "$RAMA"
  fi
fi
echo "Rama de destino: $(git -C "$DESTINO" branch --show-current)"
echo

copiar() {  # copiar <ruta relativa en origen> [ruta relativa en destino]
  local de="$ORIGEN/$1" a="$DESTINO/${2:-$1}"
  mkdir -p "$(dirname "$a")"
  cp -p "$de" "$a"
  echo "   + ${2:-$1}"
}

echo "== o2_brazos/"
for f in README.md alcanzar_poses.py poses_o2.yaml O2_brazos.md guia_o2.html; do copiar "o2_brazos/$f"; done
for d in "$ORIGEN"/o2_brazos/resultados/*_sim; do
  [ -d "$d" ] || continue
  r="o2_brazos/resultados/$(basename "$d")"
  for f in resultados.csv resumen.md serie.csv; do [ -f "$d/$f" ] && copiar "$r/$f"; done
done

echo "== robot_real/ (herramientas mínimas)"
for f in r1_comun.py ver_estado.py modo_seguro.py; do copiar "robot_real/$f"; done
if [ -f "$DESTINO/robot_real/README.md" ]; then
  echo "   = robot_real/README.md ya existe: no lo toco (el nuestro está en paquete_gitlab/robot_real_README.md)"
else
  copiar paquete_gitlab/robot_real_README.md robot_real/README.md
fi

echo "== sim/"
SIM_TODOS="r1_sim.py fake_xr.py run_sim.sh run_teleop.sh run_fake_demo.sh setup_env.sh README.md"
# sha256 de los archivos originales del equipo (commit 286ee64 de sprint/sim-teleop)
declare -A ORIGINAL=(
  [r1_sim.py]=b3b2ef7133136976ceec78b41f934e0497fb810e13ea1458edafbe1d7775976b
  [run_sim.sh]=e486fca772e2f47637d97ae318387f1b41b0410152c154cd96d3809b771d2ab5
  [run_fake_demo.sh]=aeabfea4349ab91afb911fd8e1ac176e756d20df83e3a76026c9ffad9093a50c
  [setup_env.sh]=229933f12d72b417ffa68f53af3390a49181f969bc466c3d62648d6bc1ceef9b
  [fake_xr.py]=40493234b747e59df319336a866592838378fef61dbcd1d5885f70be8b756bcc
  [README.md]=7defa6ea7635643c564e52b918903d3f598f7c4935620b88d1d400060039157b
)
PARCHES="$HOME/parches_o2"
CONFLICTOS=0
sha() { sha256sum "$1" | cut -c1-64; }

if [ ! -d "$DESTINO/sim" ]; then
  echo "   el destino no tiene sim/: copio la carpeta completa"
  for f in $SIM_TODOS; do copiar "sim/$f"; done
else
  for f in "${!ORIGINAL[@]}"; do
    a="$DESTINO/sim/$f"
    if [ ! -f "$a" ]; then
      copiar "sim/$f"
    elif [ "$(sha "$a")" = "$(sha "$ORIGEN/sim/$f")" ]; then
      echo "   = sim/$f ya está actualizado"
    elif [ "$(sha "$a")" = "${ORIGINAL[$f]}" ]; then
      copiar "sim/$f"
    else
      mkdir -p "$PARCHES"
      git -C "$ORIGEN" diff 286ee64 -- "sim/$f" > "$PARCHES/$f.patch" || true
      echo "   ! sim/$f fue modificado por otra persona: NO lo toco. Parche en $PARCHES/$f.patch"
      CONFLICTOS=1
    fi
  done
  for f in run_teleop.sh; do [ -f "$DESTINO/sim/$f" ] || copiar "sim/$f"; done
fi

echo "== .gitignore"
touch "$DESTINO/.gitignore"
for l in "third_party/" "__pycache__/" ".r1_a7_mujoco.urdf" ".r1_a5_mujoco.urdf" "*_model_cache.pkl" "MUJOCO_LOG.TXT"; do
  if ! grep -qxF "$l" "$DESTINO/.gitignore"; then echo "$l" >> "$DESTINO/.gitignore"; echo "   + $l"; fi
done

echo
echo "== git status del destino"
git -C "$DESTINO" status --short
echo
if [ "$CONFLICTOS" = 1 ]; then
  echo "ATENCIÓN: hay archivos de sim/ que no se copiaron. Para aplicar cada parche, desde $DESTINO:"
  echo "   git apply --3way ~/parches_o2/<archivo>.patch"
  echo
fi
echo "Listo. No se hizo commit. Para subirlo:"
echo "   cd $DESTINO && git add o2_brazos robot_real sim .gitignore && git commit -m \"O2: brazos A5 en simulación y robot real\""

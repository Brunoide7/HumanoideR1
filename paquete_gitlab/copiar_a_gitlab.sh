#!/usr/bin/env bash
# Copia el trabajo de O2 (brazos y torso) al repo de GitLab del equipo, SIN hacer commit.
#
# Uso (desde este repo, el de GitHub):
#   bash paquete_gitlab/copiar_a_gitlab.sh ~/humanoide                    # en la rama actual de destino
#   bash paquete_gitlab/copiar_a_gitlab.sh ~/humanoide --rama o2-brazos   # cambia (o crea) esa rama antes
#
# Para cada archivo del paquete:
#   no existe en el destino                 -> lo copia
#   igual al nuestro                        -> no hace nada
#   igual a alguna versión anterior nuestra
#   (o a la original del equipo)            -> lo reemplaza
#   otro contenido (alguien lo editó):
#       si de nuestro lado no cambió desde la última copia, o ya tiene nuestros cambios -> lo deja
#       si no                                    -> NO lo toca: deja un parche en ~/parches_o2/
#                                                   con nuestros cambios desde la última copia
# La "última copia" se guarda en <destino>/.git/o2_paquete_base (no se sube al repo).
# Se puede correr las veces que haga falta (por ejemplo, después de cada git pull de este repo).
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

# commit de este repo que se copió la última vez (9f39347 = la primera copia, del 3/12)
MARCA="$DESTINO/.git/o2_paquete_base"
BASE="$(cat "$MARCA" 2>/dev/null || echo 9f39347)"
git -C "$ORIGEN" cat-file -e "$BASE^{commit}" 2>/dev/null || BASE=""
echo "Última copia: ${BASE:-(ninguna)}"
PARCHES="$HOME/parches_o2"
rm -rf "$PARCHES"
CONFLICTOS=0
sha() { sha256sum "$1" | cut -c1-64; }

# copiar <ruta en origen> [ruta en destino]
copiar() {
  local rel="$1" dst_rel="${2:-$1}"
  local de="$ORIGEN/$rel" a="$DESTINO/$dst_rel"
  if [ ! -f "$a" ]; then
    mkdir -p "$(dirname "$a")"; cp -p "$de" "$a"; echo "   + $dst_rel (nuevo)"; return
  fi
  local s_dst; s_dst="$(sha "$a")"
  if [ "$s_dst" = "$(sha "$de")" ]; then
    echo "   = $dst_rel"; return
  fi
  # ¿es alguna versión que salió de este repo? (incluye la original del equipo, que está en la historia)
  local c
  for c in $(git -C "$ORIGEN" rev-list HEAD -- "$rel"); do
    if [ "$(git -C "$ORIGEN" show "$c:$rel" 2>/dev/null | sha256sum | cut -c1-64)" = "$s_dst" ]; then
      cp -p "$de" "$a"; echo "   ~ $dst_rel (actualizado)"; return
    fi
  done
  # Editado en el destino. Base del parche: lo que se copió la última vez (o, si no estaba, la primera versión).
  local base="$BASE"
  if [ -z "$base" ] || ! git -C "$ORIGEN" cat-file -e "$base:$rel" 2>/dev/null; then
    base="$(git -C "$ORIGEN" rev-list HEAD -- "$rel" | tail -1)"
  fi
  if git -C "$ORIGEN" show "$base:$rel" 2>/dev/null | cmp -s - "$de"; then
    echo "   = $dst_rel (editado en el destino; de nuestro lado no cambió)"; return
  fi
  mkdir -p "$PARCHES"
  local nombre; nombre="$(echo "$dst_rel" | tr '/' '_').patch"
  git -C "$ORIGEN" diff "$base" -- "$rel" | sed "s#a/$rel#a/$dst_rel#; s#b/$rel#b/$dst_rel#" > "$PARCHES/$nombre"
  if git -C "$DESTINO" apply --check -R "$PARCHES/$nombre" 2>/dev/null; then
    rm -f "$PARCHES/$nombre"
    echo "   = $dst_rel (editado en el destino; ya tiene nuestros cambios)"; return
  fi
  echo "   ! $dst_rel fue editado en el destino: NO lo toco. Parche: $PARCHES/$nombre"
  CONFLICTOS=1
}

echo "== o2_brazos/"
for f in README.md alcanzar_poses.py analizar_serie.py poses_o2.yaml O2_brazos.md guia_o2.html; do copiar "o2_brazos/$f"; done
for f in README.md instalar_jetson.sh correr.sh sesion.sh enviar_a_jetson.sh o2.sh; do copiar "o2_brazos/jetson/$f"; done
# Solo las corridas que están en git (las de referencia), no las corridas locales de prueba.
for f in $(git -C "$ORIGEN" ls-files o2_brazos/resultados); do copiar "$f"; done

echo "== robot_real/ (herramientas mínimas)"
for f in r1_comun.py ver_estado.py modo_seguro.py diagnostico_arm_sdk.py estado_robot.py quien_escucha.py soltar_brazos.py; do copiar "robot_real/$f"; done
[ -f "$DESTINO/robot_real/README.md" ] || copiar paquete_gitlab/robot_real_README.md robot_real/README.md

echo "== sim/"
for f in r1_sim.py fake_xr.py run_sim.sh run_teleop.sh run_fake_demo.sh setup_env.sh README.md; do copiar "sim/$f"; done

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
  echo "ATENCIÓN: hay archivos editados en el destino que no se tocaron. Para sumarles nuestros cambios,"
  echo "desde $DESTINO, por cada parche de ~/parches_o2/:"
  echo "   git apply --3way ~/parches_o2/<archivo>.patch"
  echo "(si dice 'Retrocediendo a la aplicación...' sin otro error, se aplicó bien)"
  echo "Después volvé a correr este script: tiene que terminar sin avisos."
  echo
else
  git -C "$ORIGEN" rev-parse HEAD > "$MARCA"
fi
echo "Listo. No se hizo commit. Para subirlo:"
echo "   cd $DESTINO && git add o2_brazos robot_real sim .gitignore && git commit -m \"O2: ...\""

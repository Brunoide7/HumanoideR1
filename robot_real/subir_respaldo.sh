#!/usr/bin/env bash
# Opción A: comprime SOLO info/, listados/, dds/ y respaldo.log de un respaldo (NO archivos/),
# revisa que no haya claves, y lo sube al repo (rama claude/blissful-dirac-bd1tjo).
# Uso:  ~/humanoider1/robot_real/subir_respaldo.sh ~/r1_respaldo/20261201_1940
set -euo pipefail
SRC="${1:?Uso: $0 <carpeta del respaldo>}"
SRC="${SRC%/}"
[ -d "$SRC" ] || { echo "No existe $SRC"; exit 1; }
REPO="$(cd "$(dirname "$0")/.." && pwd)"
NOMBRE="$(basename "$SRC")"
DEST_DIR="$REPO/respaldos"
TGZ="$DEST_DIR/respaldo_r1_${NOMBRE}.tgz"
RAMA="claude/blissful-dirac-bd1tjo"

cd "$REPO"
git checkout -q "$RAMA"
git pull -q origin "$RAMA"

PARTES=()
for p in info listados dds respaldo.log; do
  [ -e "$SRC/$p" ] && PARTES+=("$NOMBRE/$p")
done
[ ${#PARTES[@]} -gt 0 ] || { echo "No encontré info/ listados/ dds/ ni respaldo.log en $SRC"; exit 1; }

mkdir -p "$DEST_DIR"
tar czf "$TGZ" -C "$(dirname "$SRC")" "${PARTES[@]}"
echo "Comprimido: $TGZ ($(du -h "$TGZ" | cut -f1)) con: ${PARTES[*]}"

echo "Revisando posibles claves..."
HALLAZGOS=$(tar xzOf "$TGZ" | grep -a -i -n -E "password=|passwd=|psk=|token=|secret=|BEGIN .*PRIVATE KEY" | head -20 || true)
if [ -n "$HALLAZGOS" ]; then
  echo "!!! Posibles datos sensibles encontrados:"
  echo "$HALLAZGOS"
  read -r -p "¿Subir igual? (el repo es PÚBLICO) [s/N] " r
  [ "$r" = "s" ] || { rm -f "$TGZ"; echo "Cancelado, no se subió nada."; exit 1; }
else
  echo "  sin hallazgos"
fi

TAM=$(stat -c %s "$TGZ")
if [ "$TAM" -gt 95000000 ]; then
  rm -f "$TGZ"; echo "Pesa más de 95 MB: GitHub lo rechazaría. No se subió."; exit 1
fi

git add "$TGZ"
git commit -q -m "Respaldo R1 ${NOMBRE} (info, listados, DDS; sin archivos del home)"
for i in 1 2 3 4; do
  git push -q origin "$RAMA" && { echo "Subido a $RAMA: respaldos/$(basename "$TGZ")"; exit 0; }
  echo "Push falló, reintento en $((i*2)) s..."; sleep $((i*2))
done
echo "No se pudo hacer push. El commit quedó local: probá 'git push origin $RAMA'."
exit 1

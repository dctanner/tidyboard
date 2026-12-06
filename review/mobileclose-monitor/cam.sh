#!/bin/bash
# Matched native/CAM/force-cut pin-partitions; only a new disk scratch, no fabrication or uploads.
set -euo pipefail
cd "$(dirname "$0")/../.."; D=$PWD/review/mobileclose-monitor; W=$(realpath -m "${1:?new disk scratch}"); test ! -e "$W"; mkdir -p "$W/films"; B=$PWD/hardware/mobileclose-monitor/tidyboard.kicad_pcb; A=$PWD/manufacturing/size25
source "$HOME/.local/share/seeed-kicad-mcp/env.sh";export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TMPDIR="$W"
export PYTHONPATH="$A:$PYTHONPATH:${CAD_SITE:-$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages}:${CAM_SITE:-$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages}:$PWD/hardware/tidyboard/tools"
sha256sum "$B" > "$W/input.sha256";for state in saved refill;do args=();[[ $state != refill ]] || args+=(--refill-zones);kicad-cli pcb drc --schematic-parity --severity-all --exit-code-violations --format json "${args[@]}" -o "$W/$state.json" "$B";done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "${B%.*}.kicad_sch";python3 "$D/pins.py" "$W" | tee "$W/pins.log"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen -o "$W/films" "$B";kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B"
python3 "$A/register.py" "$B" "$W/films" > "$W/register.json";python3 "$A/cam_audit.py" "$W/films" "$W/pins.csv" "$W/partitions.json" | tee "$W/film.log";sha256sum -c "$W/input.sha256"

#!/usr/bin/env bash
# From checkout with KiCad 10 and shapely=2.2.0, gerbonara=1.6.3 in PYTHONPATH.
# Write exclusively under a new disk-backed directory. The optional third argument
# is the natively measured CM5R5 solid-bounds input; without it no Z sign-off.
set -euo pipefail
cd "$(dirname "$0")/../../.."; source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export PYTHONDONTWRITEBYTECODE=1
H=hardware/tidyboard; T=$H/tools; B=${1:-$H/tidyboard.kicad_pcb}; W=$(realpath -m "${2:?pass NEW_WORK_DIR as argument 2}"); mkdir "$W"; mkdir "$W/tmp"; export TMPDIR="$W/tmp"; B=$(realpath "$B")
sha256sum "$B" > "$W/input.sha256"
for kind in saved refill; do args=(); if [[ $kind == refill ]];then args+=(--refill-zones);fi; kicad-cli pcb drc "${args[@]}" --severity-all --schematic-parity --exit-code-violations --format json -o "$W/$kind.json" "$B";done
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/cam" "$B"
kicad-cli pcb export drill --excellon-separate-th -o "$W/cam" "$B"; (cd "$W"; sha256sum cam/* > plots.sha256)
python3 $T/cam_audit.py "$W/cam" "$H/checks/all-pins.csv" > "$W/continuity.txt"; python3 $T/process_holes.py "$B" > "$W/holes.json"; python3 $T/process_cam.py "$W/cam" "$W/holes.json" > "$W/features.json"
extra=();if [[ -n ${3:-} ]]; then extra+=(--cm5-bounds "$(realpath "$3")");fi
python3 $T/fit_paths.py "$B" "${extra[@]}" > "$W/fit.json"
python3 - "$W/fit.json" <<'PY'
import json,sys
r=json.load(open(sys.argv[1]));assert not r['objections'] and r['underside']['stack_nominal_mm']==4
PY
sha256sum -c "$W/input.sha256"

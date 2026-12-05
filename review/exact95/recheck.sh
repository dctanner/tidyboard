#!/usr/bin/env bash
# Read-only checks; requires KiCad 10, pcbnew, Shapely 2 and Gerbonara. Run in repository root.
set -euo pipefail
W=$(realpath -m "${1:?specify NEW private output directory}"); [[ ! -e $W ]]; umask 077; mkdir -p "$W/tmp" "$W/films"
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH="${PYTHONPATH:-}:${CAD_SITE:-$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages}:${CAM_SITE:-$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages}:$PWD/hardware/tidyboard/tools"
H=hardware/exact95; B=$H/tidyboard.kicad_pcb; T=hardware/tidyboard/tools
[[ $(kicad-cli version) == 10.0.8 ]]; sha256sum "$B" >"$W/native.sha256"
for x in saved refill; do opt=(); [[ $x == saved ]] || opt+=(--refill-zones); kicad-cli pcb drc "${opt[@]}" --severity-all --schematic-parity --format json --exit-code-violations -o "$W/$x.json" "$B"; done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "$H/tidyboard.kicad_sch"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B"
kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B"
python3 "$T/cam_audit.py" "$W/films" hardware/tidyboard/checks/all-pins.csv "$W/partitions.json" | tee "$W/film.txt"
python3 "$T/process_holes.py" "$B" >"$W/holes.json"; python3 "$T/process_cam.py" "$W/films" "$W/holes.json" >"$W/features.json"
(cd "$W/films"; tar --sort=name --mtime=@0 --owner=0 --group=0 -czf "$W/inspection-only.tgz" .)
python3 manufacturing/minsize/selected/panel.py "$B" >"$W/panel.json"
bounds=${CM5_BOUNDS:-/var/tmp/fit-close/cm5bounds.json}; [[ $(sha256sum "$bounds" | cut -d' ' -f1) == 345cff9ebe01c9bf778234ca0ff8c0e0393abf292c1c7974a1dbd810b9327cd8 ]]; python3 "$T/fit_paths.py" "$B" --cm5-bounds "$bounds" >"$W/fit.json"
python3 manufacturing/si/paths.py "$B" --mux >"$W/paths.json"
python3 review/exact95/process_screen.py "$B" "$W" >"$W/process.json"
sha256sum -c "$W/native.sha256"
python3 review/exact95/audit95.py --fresh "$W"

#!/bin/bash
# Read-only inspection; actual 13 films + two drills on disk, not fabrication outputs.
set -euo pipefail
B=$PWD/hardware/compact-hybrid/tidyboard.kicad_pcb; W=${1:?empty disk scratch}; test ! -e "$W";mkdir -p "$W"/{films,tmp};source "$HOME/.local/share/seeed-kicad-mcp/env.sh";export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/manufacturing/size25:$PWD/hardware/tidyboard/tools:$PYTHONPATH:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages"; umask 077
for run in saved refill;do args=(); [[ $run == saved ]] || args+=(--refill-zones); kicad-cli pcb drc --format json --severity-all --schematic-parity "${args[@]}" -o "$W/$run.json" "$B";done
kicad-cli sch erc --format json --severity-all -o "$W/erc.json" "${B%.*}.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o "$W/pins.xml" "${B%.*}.kicad_sch"; python3 review/compact-power/check.py "$W/pins.xml" "$W/expected.csv"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B"
kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B"
python3 hardware/tidyboard/tools/process_holes.py "$B" >"$W/holes.json"; python3 manufacturing/size25/process_cam.py "$W/films" "$W/holes.json" >"$W/features.json";python3 review/exact95/process_screen.py "$B" "$W" >"$W/process.json"
python3 review/compact-route/register_native.py "$B" "$W/films" >"$W/register.json"; python3 manufacturing/size25/cam_audit.py "$W/films" "$W/expected.csv" "$W/partitions.json" | tee "$W/film.log"
python3 hardware/tidyboard/tools/fit_paths.py "$B" --cm5-bounds /var/tmp/fit-close/cm5bounds.json >"$W/fit.json";python3 manufacturing/size25/paths.py "$B" --mux >"$W/paths.json"; python3 manufacturing/minsize/selected/panel.py "$B" >"$W/panel.json";python3 review/compact-route/heat.py "$B" "$W/films" >"$W/heat.json";python3 manufacturing/size25/six/surfaces.py "$W/films" "$B" >"$W/reference.json"

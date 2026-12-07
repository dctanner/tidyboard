#!/bin/bash
# Exact inspection artwork only. Run from repository root with private new output directory.
set -eu -o pipefail
W=$(realpath -m "${1:?fresh private directory}"); test ! -e "$W"; mkdir -p "$W/films"; source review/compact-bias/env.sh; B=${2:-hardware/lowz-fets/tidyboard.kicad_pcb}; A=manufacturing/size25
sha256sum "$B" >"$W/identity"; for mode in saved refill; do opts=(); [[ $mode = refill ]] && opts+=(--refill-zones); kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations "${opts[@]}" --format json -o "$W/$mode.json" "$B"; done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "${B%.*}.kicad_sch"; kicad-cli sch export netlist --format kicadxml -o "$W/pins.xml" "${B%.*}.kicad_sch"; python3 review/compact-bias/expected.py "$W/pins.xml" "$W/expected.csv"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B"; kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B"
python3 review/compact-route/register_native.py "$B" "$W/films" >"$W/register.json";python3 "$A/cam_audit.py" "$W/films" "$W/expected.csv" "$W/partitions.json" | tee "$W/film.log";python3 hardware/tidyboard/tools/process_holes.py "$B" >"$W/holes.json";python3 "$A/process_cam.py" "$W/films" "$W/holes.json" >"$W/features.json";python3 review/exact95/process_screen.py "$B" "$W" >"$W/process.json";sha256sum -c "$W/identity"

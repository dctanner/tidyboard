#!/bin/bash
set -euo pipefail
W=$(realpath -m "${1:?new private directory}");test ! -e "$W"; mkdir -p "$W/films";D=review/compact-bias;source "$D/env.sh";B=hardware/compact-bias/tidyboard.kicad_pcb;A=manufacturing/size25
# KiCad may emit a .prl: never let GUI/CLI state pollute the checked-in project.
mkdir -p "$W/src/hardware"; cp -R hardware/compact-bias "$W/src/hardware/"; for lib in carrier battery servo outputs usb-argo guard; do ln -s "$PWD/hardware/$lib" "$W/src/hardware/$lib"; done; B="$W/src/$B"; test "$(kicad-cli version)" = 10.0.8
sha256sum "$B" >"$W/identity";for mode in saved refill;do o=();[[ $mode = refill ]] && o+=(--refill-zones);kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations "${o[@]}" --format json -o "$W/$mode.json" "$B";done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "${B%.*}.kicad_sch";kicad-cli sch export netlist --format kicadxml -o "$W/pins.xml" "${B%.*}.kicad_sch";python3 "$D/expected.py" "$W/pins.xml" "$W/expected.csv";
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B";kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B";
python3 review/compact-route/register_native.py "$B" "$W/films" > "$W/register.json";python3 "$A/cam_audit.py" "$W/films" "$W/expected.csv" "$W/partitions.json" | tee "$W/film.log";python3 hardware/tidyboard/tools/process_holes.py "$B" >"$W/holes.json";python3 "$A/process_cam.py" "$W/films" "$W/holes.json" >"$W/features.json";python3 review/exact95/process_screen.py "$B" "$W" > "$W/process.json";
python3 hardware/tidyboard/tools/fit_paths.py "$B" --cm5-bounds /var/tmp/fit-close/cm5bounds.json >"$W/fit.json";python3 "$A/paths.py" "$B" --mux >"$W/paths.json";python3 manufacturing/minsize/selected/panel.py "$B" >"$W/panel.json";python3 review/compact-route/heat.py "$B" "$W/films" >"$W/heat.json";sha256sum -c "$W/identity"

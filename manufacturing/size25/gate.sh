#!/usr/bin/env bash
# Read-only on board inputs. No router, order, network, re-used films, or stale zone override.
set -euo pipefail
A=$(cd "$(dirname "$0")" && pwd); R=$(cd "$A/../.." && pwd); cd "$R"
B=$(realpath "${1:?BOARD beside its matching .kicad_pro/.kicad_sch/.kicad_dru}"); W=$(realpath -m "${2:?NEW private directory on disk}"); test $# = 2; test ! -e "$W"; umask 077; mkdir -p "$W"/{tmp,films}
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH="$A:${PYTHONPATH:-}:${CAD_SITE:-$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages}:${CAM_SITE:-$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages}:$R/hardware/tidyboard/tools"
[[ $(kicad-cli version) == 10.0.8 ]]; [[ ${PYTHONOPTIMIZE:-0} == 0 ]]; for e in kicad_dru kicad_pro kicad_sch; do test -s "${B%.*}.$e"; done
sha256sum "$B" >"$W/board.sha256"; L=$(python3 -c 'from fabstack import native;import sys;print(",".join(native(sys.argv[1])["layers"]))' "$B")
for d in saved refill; do opts=(); [[ $d != refill ]] || opts+=(--refill-zones); kicad-cli pcb drc --severity-all --schematic-parity --format json "${opts[@]}" -o "$W/$d.json" "$B"; done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "${B%.*}.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o "$W/pins.xml" "${B%.*}.kicad_sch"
kicad-cli pcb export gerbers --check-zones -l "$L,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste" -o "$W/films" "$B"
kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B"
python3 "$A/register.py" "$B" "$W/films" > "$W/register.json"
python3 "$A/population.py" "$B" > "$W/expected.csv"
python3 "$A/cam_audit.py" "$W/films" "$W/expected.csv" "$W/partitions.json" | tee "$W/film.log"
python3 hardware/tidyboard/tools/process_holes.py "$B" > "$W/holes.json"; python3 "$A/process_cam.py" "$W/films" "$W/holes.json" > "$W/features.json"
python3 review/exact95/process_screen.py "$B" "$W" > "$W/process.json"
bounds=${CM5_BOUNDS:-/var/tmp/fit-close/cm5bounds.json}; [[ $(sha256sum "$bounds" | cut -d' ' -f1) == 345cff9ebe01c9bf778234ca0ff8c0e0393abf292c1c7974a1dbd810b9327cd8 ]]
python3 hardware/tidyboard/tools/fit_paths.py "$B" --cm5-bounds "$bounds" > "$W/fit.json"
python3 "$A/paths.py" "$B" --mux > "$W/paths.json"; python3 manufacturing/minsize/selected/panel.py "$B" > "$W/panel.json"
sha256sum -c "$W/board.sha256"
python3 "$A/finish.py" "$B" "$W" > "$W/gate.json"
printf 'ENGINEERING CHECK ONLY: %s/gate.json\n' "$W"

#!/usr/bin/env bash
# Engineering only; new disk-backed output directory; no release outputs.
set -euo pipefail; umask 077
D=$(cd "$(dirname "$0")" && pwd); R=$(cd "$D/../.." && pwd); cd "$R"
B=$(realpath "${1:?trial PCB}"); W=$(realpath -m "${2:?new gate dir}"); test ! -e "$W"; mkdir -p "$W/films" "$W/tmp"
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="${PYTHONPATH:-}:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages:$R/hardware/tidyboard/tools:$R/manufacturing/size25"
[[ $(kicad-cli version) == 10.0.8 && ${PYTHONOPTIMIZE:-0} == 0 ]]; S=${B%.*}.kicad_sch
for mode in saved refill; do opts=(); [[ $mode != refill ]] || opts+=(--refill-zones); kicad-cli pcb drc --schematic-parity --severity-all --exit-code-violations --format json "${opts[@]}" -o "$W/$mode.json" "$B"; done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "$S"; kicad-cli sch export netlist --format kicadxml -o "$W/pins.xml" "$S"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B"
kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B"
A=manufacturing/size25
python3 "$A/register.py" "$B" "$W/films" > "$W/register.json"; python3 "$D/contract.py" pins > "$W/expected.csv"; python3 "$D/contract.py" bom > "$W/selections.csv"
python3 "$A/cam_audit.py" "$W/films" "$W/expected.csv" "$W/partitions.json" | tee "$W/film.log"
python3 manufacturing/final/reconcile.py --board "$B" --sch "$S" --selections "$W/selections.csv" --out "$W/bom"
python3 hardware/tidyboard/tools/process_holes.py "$B" > "$W/holes.json"; python3 "$A/process_cam.py" "$W/films" "$W/holes.json" > "$W/features.json"; python3 review/exact95/process_screen.py "$B" "$W" > "$W/process.json"
python3 "$D/check.py" "$B" "$W" | tee "$W/check.json"

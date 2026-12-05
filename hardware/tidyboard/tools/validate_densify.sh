#!/usr/bin/env bash
# Offline inspection only. Run in this checkout with KiCad 10 + Shapely 2.2,
# Gerbonara 1.6.3 and SciPy on PYTHONPATH; pass the measured CM5R5 solids JSON.
set -euo pipefail
cd "$(dirname "$0")/../../.."; source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
W=$(realpath -m "${1:?fresh disk scratch}"); bounds=$(realpath "${2:?private measured CM5R5 bounds}"); [[ ! -e $W/cam ]]; mkdir -p "$W"; export TMPDIR="$W" PYTHONDONTWRITEBYTECODE=1
H=hardware/tidyboard; T=$H/tools; O=${EVIDENCE:-$H/checks/densify}; B=$H/tidyboard.kicad_pcb; mkdir -p "$O"
python3 -c 'import shapely,gerbonara;assert shapely.__version__=="2.2.0" and gerbonara.__version__=="1.6.3"'
kicad-cli version
for mode in saved refill; do opts=(); [[ $mode == saved ]] || opts+=(--refill-zones); kicad-cli pcb drc "${opts[@]}" --severity-all --schematic-parity --exit-code-violations --format json -o "$O/drc-$mode.json" "$B"; done
python3 "$T/fit_paths.py" "$B" --cm5-bounds "$bounds" > "$O/fit.json"; python3 -c 'import json,sys;j=json.load(open(sys.argv[1]));assert not j["objections"] and j["underside"]["stack_nominal_mm"]==4' "$O/fit.json"
python3 "$T/fit_audit.py" "$B" > "$O/carrier.json"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/cam" "$B"; kicad-cli pcb export drill --excellon-separate-th -o "$W/cam" "$B"
python3 "$T/process_holes.py" "$B" > "$W/holes.json"; python3 "$T/cam_audit.py" "$W/cam" "$H/checks/all-pins.csv" > "$O/cam.txt"; python3 "$T/process_cam.py" "$W/cam" "$W/holes.json" > "$W/features.json"; python3 "$T/keyed_inspect.py" "$W" "$O" > "$O/inspection.json"
tar -C "$W/cam" -czf "$O/inspection-only-cam.tar.gz" .; (cd "$W/cam" && sha256sum *) > "$O/cam.sha256"
python3 "$T/compact_power.py" "$B" > "$O/compact-power.json"; OPENBLAS_NUM_THREADS=1 python3 "$T/pack_mesh.py" "$B" > "$O/pack-mesh.json"; python3 "$T/pack_loops.py" --checks "$O" > "$O/pack-loops.json"
sha256sum "$B"

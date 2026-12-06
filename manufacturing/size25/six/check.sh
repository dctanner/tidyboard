#!/usr/bin/env bash
# Independent check for this six-layer experiment, uses existing full CAM geometry.
set -euo pipefail
B=$(realpath "$1"); W=$(realpath -m "$2"); [[ ! -e "$W" ]]; mkdir -p "$W/tmp" "$W/films";T=hardware/tidyboard/tools
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; [[ $(kicad-cli version) == 10.0.8 ]]; export TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH="${PYTHONPATH:-}:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages:$PWD/$T"
sha256sum "$B" >"$W/native.sha256"
for x in saved refill;do opt=(); [[ $x == saved ]] || opt+=(--refill-zones);kicad-cli pcb drc "${opt[@]}" --severity-all --schematic-parity --format json -o "$W/$x.json" "$B";done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "${B%.kicad_pcb}.kicad_sch"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B"
kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B"
python3 "$T/cam_audit.py" "$W/films" hardware/tidyboard/checks/all-pins.csv "$W/partitions.json" | tee "$W/film.txt"
python3 "$T/process_holes.py" "$B" >"$W/holes.json";python3 "$T/process_cam.py" "$W/films" "$W/holes.json" >"$W/features.json";python3 review/exact95/process_screen.py "$B" "$W" >"$W/process.json"
python3 manufacturing/minsize/selected/panel.py "$B" >"$W/panel.json";python3 "$T/fit_paths.py" "$B" --cm5-bounds /var/tmp/fit-close/cm5bounds.json >"$W/fit.json"; python3 manufacturing/si/paths.py "$B" --mux >"$W/paths.json"
python3 review/exact95/sections.py .scratch/proven95/films "$W/films" >"$W/sections.json"
sha256sum -c "$W/native.sha256"
python3 - "$W" <<'PY'
from pathlib import Path
import sys,json,gzip
w=Path(sys.argv[1]);load=lambda p:json.load(p.open());
for tag in ['saved','refill']:
 j=load(w/(tag+'.json'));assert all(not j[k] for k in ('violations','unconnected_items','schematic_parity'))
sys.path.insert(0,'manufacturing/assembly');from audit import erc
j=erc(json.load(gzip.open('review/exact95/native/erc.json.gz')));q=erc(load(w/'erc.json'));assert j==q and sum(q.values())==41,'ERC changed'
assert not load(w/'features.json')['issues'];assert not load(w/'process.json')['mismatches'];assert not load(w/'fit.json')['objections'];print('Native, refilled, ERC, process flags and fit checks passed. Not a release.')
PY

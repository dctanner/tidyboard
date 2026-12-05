#!/usr/bin/env bash
# Offline. KiCad 10 + Shapely 2.2.0 + Gerbonara 1.6.3. No files under /tmp.
# Optional third argument is previously authenticated cm5_measure.py output; required for Z evidence.
set -euo pipefail
cd "$(dirname "$0")/.."; w=${1:?absolute empty scratch directory}; out=${2:?output dir}; bounds=${3:?private measured cm5 bounds}; mkdir -p "$w" "$out"; w=$(realpath "$w"); out=$(realpath "$out"); [[ ! -e $w/cam ]] || { echo 'Use fresh scratch' >&2; exit 2; }
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TMPDIR="$w" PYTHONDONTWRITEBYTECODE=1
python3 -c 'import gerbonara,shapely; assert gerbonara.__version__=="1.6.3" and shapely.__version__=="2.2.0"'; d=hardware/tidyboard; t=$d/tools; b=$d/tidyboard.kicad_pcb
kicad-cli version; kicad-cli pcb drc --refill-zones --severity-all --schematic-parity --exit-code-violations "$b" -o "$w/drc.rpt"; kicad-cli sch erc --format json "$d/tidyboard.kicad_sch" -o "$w/erc.json"; python3 - "$w/erc.json" <<'PY'
import sys,json,collections
v=[i for s in json.load(open(sys.argv[1]))['sheets'] for i in s['violations']];print('ERC:',collections.Counter(i['severity'] for i in v));assert not any(i['severity']=='error' for i in v)
PY
python3 "$t/test_keyed_parts.py" "$bounds"
python3 "$t/fit_paths.py" "$b" --cm5-bounds "$bounds" > "$out/fit.json"
python3 - "$out/fit.json" <<'PY'
import json,sys
f=json.load(open(sys.argv[1]));assert not f['objections'],f['objections'];a=f['underside']['all_intersections'];assert a['projected_bodies']['R53']['margin_mm']>0 and sum(r['ref']=='SW3' for r in a['projected_plated_lands'])==2 and len(a['projected_locator_pegs'])>=2;assert f['underside']['stack_nominal_mm']==4.0 and abs(a['open_latch_margin_with_standoff_mm']-.050)<.002 and min(a['approach_margins_with_standoff_mm'].values())>0  # pre-latch before module install even at nominal +0.05 mm
PY
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$w/cam" "$b"; kicad-cli pcb export drill --excellon-separate-th -o "$w/cam" "$b"
python3 "$t/process_holes.py" "$b" > "$w/holes.json"; python3 "$t/process_cam.py" "$w/cam" "$w/holes.json" > "$w/features.json"; python3 "$t/cam_audit.py" "$w/cam" "$d/checks/all-pins.csv" | tee "$out/cam.txt"; python3 "$t/keyed_inspect.py" "$w" "$out" | tee "$out/summary.json"
(cd "$w/cam"; sha256sum *) > "$out/cam.sha256"

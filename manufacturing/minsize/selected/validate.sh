#!/usr/bin/env bash
# Full offline inspection; writes evidence into private scratch, not the committed snapshots.
set -euo pipefail
cd "$(dirname "$0")/../../.."; W=$(realpath -m "${1:?new disk-backed directory}"); [[ ! -e $W ]]; mkdir -p "$W"; export TMPDIR="$W" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; H=hardware/tidyboard; B=$H/tidyboard.kicad_pcb; T=$H/tools; D=manufacturing/minsize/selected
: "${CM5_BOUNDS:?local measurements from authenticated CM5R5 solid}" "${FEM_PY:?python with numpy/scipy/triangle/shapely}"; [[ $(sha256sum "$CM5_BOUNDS" | cut -d' ' -f1) == 345cff9ebe01c9bf778234ca0ff8c0e0393abf292c1c7974a1dbd810b9327cd8 ]]
python3 "$D/check.py"; bash "$D/rebuild.sh" "$W/replay"; export EVIDENCE="$W/evidence"; bash "$T/validate_densify.sh" "$W/electrical" "$CM5_BOUNDS"
mkdir "$W/old-cam"; tar -xf manufacturing/final/inspection-only-cam.tar.gz -C "$W/old-cam"
python3 "$T/densify_audit.py" --allow-hdmi-fillet "$W/replay/base/tidyboard.kicad_pcb" "$B" "$W/old-cam/cam" "$W/electrical/cam" > "$EVIDENCE/geometry.json"
python3 "$D/panel.py" "$B" > "$EVIDENCE/panel.json"
python3 - "$D/evidence/selected-panel.json" "$EVIDENCE/panel.json" <<'PY'
import json,sys
expected,actual=(json.load(open(p))[0] for p in sys.argv[1:])
for field in ('sha256','settings','actual_box_mm','assembled_bbox_mm','panels'):
 if actual[field]!=expected[field]:raise SystemExit(f'Panel regression: {field} differs from selected witness')
if abs(actual['actual_area_mm2']-expected['actual_area_mm2'])>.001:raise SystemExit('Polygon area regression')
PY
python3 manufacturing/final/reconcile.py --out "$EVIDENCE/assembly"; cmp "$EVIDENCE/assembly/bom-per-ref.csv" manufacturing/final/data/bom-per-ref.csv
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "$H/tidyboard.kicad_sch"; python3 - "$W/erc.json" <<'PY'
import sys,json,collections
assert collections.Counter(v['severity'] for s in json.load(open(sys.argv[1]))['sheets'] for v in s['violations'])=={'warning':41}
PY
python3 "$T/host_copper.py" "$B" "$W/host.json.gz"; for pitch in .30 .075; do for name in stress distributed; do extra=(); [[ $name != distributed ]] || extra+=(--distributed); PYTHONPATH="${FEM_PATH:-}" "$FEM_PY" "$T/host_fem.py" "$W/host.json.gz" "$EVIDENCE/$name$pitch.json" "$pitch" "${extra[@]}"; done; done
python3 "$T/test_joined_loads.py" --checks "$EVIDENCE" > "$EVIDENCE/loads.json"; if python3 "$T/test_joined_loads.py" --checks "$EVIDENCE" --release >/dev/null; then echo 'Unexpected release pass' >&2;exit 1;fi
printf 'PASS geometry/continuity/fit/current regression. HOLD production and operation. Results: %s\n' "$EVIDENCE"

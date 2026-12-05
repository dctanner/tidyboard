#!/usr/bin/env bash
# Run locally in an engineering checkout. Never build/order/operate from these files.
# Input: CM5_BOUNDS path to 1,076 measured CM5R5 boxes; FEM_PY supports scipy/numpy/triangle/shapely.
# Board Python must import KiCad 10 pcbnew, scipy, numpy, Shapely 2 and Gerbonara 1.6.3.
set -eu -o pipefail
cd "$(dirname "$0")/../../.."; source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
H=hardware/tidyboard; B=$H/tidyboard.kicad_pcb; T=$H/tools; : "${CM5_BOUNDS:?Supply local R5 bounds, not a substitute module}"; : "${FEM_PY:?Supply absolute Python path for FEM}"
test "$(sha256sum "$CM5_BOUNDS" | cut -d' ' -f1)" = 345cff9ebe01c9bf778234ca0ff8c0e0393abf292c1c7974a1dbd810b9327cd8
mkdir -p "${WORK_PARENT:-$H/.work}"
W=$(mktemp -d -p "${WORK_PARENT:-$H/.work}" seam-XXXXXXXX); O=$W/checks; mkdir -p "$O" "$W/cam"; echo "Review only: $W"
git show "d2847e3:$B" > "$W/base.kicad_pcb"; cp "$H/tidyboard.kicad_pro" "$W/base.kicad_pro";cp "$H/tidyboard.kicad_dru" "$W/base.kicad_dru"; python3 "$T/pack_seam.py" "$W/base.kicad_pcb" "$W/rebuilt.kicad_pcb"; cmp "$W/rebuilt.kicad_pcb" "$B"
for mode in saved refill; do extra=(); [[ $mode != refill ]] || extra+=(--refill-zones);kicad-cli pcb drc "${extra[@]}" --severity-all --schematic-parity --exit-code-violations -o "$O/drc-$mode.txt" "$B"; done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "$H/tidyboard.kicad_sch";python3 -c 'import collections,json,sys; assert collections.Counter(i["severity"] for s in json.load(open(sys.argv[1]))["sheets"] for i in s["violations"])=={"warning":41}' "$W/erc.json"; python3 "$T/verify.py" >"$O/native.txt"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/cam/" "$B";kicad-cli pcb export drill --excellon-separate-th -o "$W/cam/" "$B"
python3 "$T/cam_audit.py" "$W/cam" "$H/checks/all-pins.csv" >"$O/cam.txt"; python3 "$T/process_holes.py" "$B" >"$W/holes.json"; python3 "$T/process_cam.py" "$W/cam" "$W/holes.json" >"$W/features.json"; python3 "$T/keyed_inspect.py" "$W" "$O" >"$O/inspection.json"
python3 "$T/fit_paths.py" "$B" --cm5-bounds "$CM5_BOUNDS" >"$O/fit.json"; python3 "$T/test_keyed_parts.py" "$CM5_BOUNDS" >"$O/keyed.txt"
python3 "$T/compact_power.py" >"$O/compact-power.json";python3 "$T/pack_mesh.py" >"$O/pack-mesh.json";python3 "$T/pack_loops.py" --checks "$O" >"$O/pack-loops.json";python3 "$T/host_copper.py" "$B" "$W/host.json.gz"
for pitch in .075 .30; do for name in distributed stress; do extra=(); [[ $name != distributed ]] || extra+=(--distributed); PYTHONPATH="${FEM_PATH:-}" "$FEM_PY" "$T/host_fem.py" "$W/host.json.gz" "$O/$name$pitch.json" "$pitch" "${extra[@]}"; done; done
python3 "$T/test_joined_loads.py" --checks "$O" >"$O/loads.json"; if python3 "$T/test_joined_loads.py" --checks "$O" --release >/dev/null; then echo 'Unexpected release pass' >&2;exit 1; fi
python3 "$T/test_pack_seam.py" "$W/base.kicad_pcb" "$O" >"$O/geometry.json";python3 "$T/seam_panel.py" "$W/base.kicad_pcb" "$B" >"$O/panel.json";echo "PASS: revision-bound numerical checks only. HOLD fabrication and operation. Results: $O"

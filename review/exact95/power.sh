#!/usr/bin/env bash
# Replay offline reviewed model code from the two pinned research checkouts.
# No access to remote Git/networks. Neither model is hardware validation.
set -euo pipefail
R=$(pwd); exact=$(realpath "${EXACT_TREE:-../exact}"); relief=$(realpath "${RELIEF_TREE:-../relief}"); W=$(realpath -m "${1:?NEW scratch}"); [[ ! -e $W ]]; mkdir -p "$W"; B="$R/hardware/exact95/tidyboard.kicad_pcb"; P=${FEM_PYTHON:-$relief/.git/closure/fem-venv/bin/python}; export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for d in "$exact" "$relief"; do git -C "$d" diff --quiet HEAD; done
[[ $(git -C "$exact" rev-parse HEAD) == 805e980f7896aaa450cc493bedd658cec859c59c && $(git -C "$relief" rev-parse HEAD) == 34a1e9a8628b8441c20de97f04633639e7ac7b6b ]]
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export PYTHONPATH="$PYTHONPATH:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages"; fem(){ env -u LD_LIBRARY_PATH -u PYTHONPATH "$P" "$@"; }
cd "$relief"; for check in joined_power shared_ground; do python3 exploration/relief/$check.py export "$B" "$W/$check.json.gz"; done
(for a in .30 .15; do fem exploration/relief/joined_power.py solve "$W/joined_power.json.gz" "$W/pack-$a.json" "$a"; done) >"$W/pack.log" 2>&1 & pack=$!
(for a in .15 .075; do fem exploration/relief/shared_ground.py solve "$W/shared_ground.json.gz" "$W/coupled-$a.json" "$a"; done) >"$W/coupled.log" 2>&1 & coupled=$!
cd "$exact"; python3 hardware/tidyboard/tools/host_copper.py "$B" "$W/host.json.gz"; python3 - "$R/review/exact95/native/panel.json" "$W/host-input.json" "$B" <<'PY'
import sys,hashlib,json,pathlib
j=json.load(open(sys.argv[1]))[0];digest=hashlib.sha256(pathlib.Path(sys.argv[3]).read_bytes()).hexdigest();assert j['sha256']==digest;pathlib.Path(sys.argv[2]).write_text(json.dumps(dict(board_sha256=digest,outer_bounding_mm=j['actual_box_mm'])))
PY
for a in .30 .075; do FEM_SNAP_MM=.0001 fem exploration/closure/finish95/hostscreen.py "$W/host.json.gz" "$W/host-input.json" "$W/host-$a.json" "$a"; done >"$W/host.log" 2>&1
wait "$pack"; wait "$coupled"

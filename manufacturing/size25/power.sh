#!/usr/bin/env bash
# 100% local, source-authored filled copper on every numbered layer. Expected KiCad and isolated FEM environments.
set -euo pipefail
A=$(cd "$(dirname "$0")" && pwd); R=$(cd "$A/../.." && pwd); cd "$R"; B=$(realpath "${1:?native board}"); G=$(realpath "${2:?fresh gate.json}"); W=$(realpath -m "${3:?new disk workspace}"); test ! -e "$W"; umask 077; mkdir -p "$W/tmp"; export TMPDIR="$W/tmp" OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
: "${FEM_PYTHON:?isolated Python with numpy, scipy, shapely>=2 and triangle, e.g. historic relief FEM venv}"; P=$FEM_PYTHON; export FEM_SNAP_MM=.0001; export FEM_BARREL_MM=${FEM_BARREL_MM:-.018}
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export PYTHONPATH="${PYTHONPATH:-}:$R/hardware/tidyboard/tools:$A"
python3 -c 'from pathlib import Path;import hashlib,json,sys; from population import HARNESS; g=json.load(open(sys.argv[2])); eco=g["board_sha256"]==HARNESS; assert g["board_sha256"]==hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest() and (g["pure_named_islands"],g["numbered_identities"])==((321,1054) if eco else (322,1056)) and g["native_pcb_and_xml_pin_agreement"] and (g["copper_layers"]==6 or g["size_eligible_8L"])' "$B" "$G"
for model in shared_ground joined_power; do
 python3 "$A/power/$model.py" export "$B" "$W/$model.json.gz"
 if [[ $model == joined_power ]]; then meshes=(.30 .15); else meshes=(.15 .075); fi
 for area in "${meshes[@]}"; do env -u PYTHONPATH -u LD_LIBRARY_PATH "$P" "$A/power/$model.py" solve "$W/$model.json.gz" "$W/$model-$area.json" "$area"; done
done
python3 "$A/power/result.py" "$B" "$W"

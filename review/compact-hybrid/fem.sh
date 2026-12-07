#!/bin/bash
set -euo pipefail
B=hardware/compact-hybrid/tidyboard.kicad_pcb; W=${1:?disk directory}; which=${2:?hot or feed};mkdir -p "$W/tmp"; source "$HOME/.local/share/seeed-kicad-mcp/env.sh";export TMPDIR="$W/tmp" OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FEM_SNAP_MM=.0001 FEM_BARREL_MM=.018 PYTHONPATH="$PWD/hardware/tidyboard/tools:$PWD/manufacturing/size25:$PYTHONPATH:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages"; FEM=${FEM_PYTHON:-$HOME/.cache/tidyboard-finish95-fteLjc/relief/.git/closure/fem-venv/bin/python}; args=(--compact-hybrid); ds=(.15 .075)
if [[ $which == feed ]]; then args=(--compact-hybrid); ds=(.30 .15);elif [[ $which != hot ]];then exit 2;fi
python3 -B review/compact-power/$which.py export "$B" "$W/$which.gz" "${args[@]}"
for den in "${ds[@]}";do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" review/compact-power/$which.py solve "$W/$which.gz" "$W/$which$den.json" "$den" "${args[@]}"; [[ $which != hot ]] || python3 -B review/compact-hybrid/corners.py "$W/hot$den.json" "$W/corner$den.json";done

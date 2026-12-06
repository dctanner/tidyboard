#!/usr/bin/env bash
# All model inputs exported from this exact candidate. Donor checkouts supply pinned solver code only.
set -euo pipefail
R=$PWD;B=$(realpath "$1");W=$(realpath -m "$2");[[ ! -e $W ]];mkdir -p "$W";umask 077
RESEARCH=${RESEARCH:-$HOME/.cache/tidyboard-finish95-fteLjc};export TB_EXACT=$RESEARCH/exact;REL=$RESEARCH/relief
[[ $(git -C "$REL" rev-parse HEAD) == 34a1e9a8628b8441c20de97f04633639e7ac7b6b && $(git -C "$TB_EXACT" rev-parse HEAD) == 805e980f7896aaa450cc493bedd658cec859c59c ]];for p in "$REL" "$TB_EXACT";do git -C "$p" diff --quiet HEAD;done
FP=$REL/.git/closure/fem-venv/bin/python;export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 TMPDIR=$W;source "$HOME/.local/share/seeed-kicad-mcp/env.sh";export PYTHONPATH="$PYTHONPATH:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$R/hardware/tidyboard/tools:$R/review/exact95";
python3 - "$B" >"$W/geometry.json" <<'PY'
import sys,json
from pathlib import Path
from geometry import run
j=run(Path(sys.argv[1]));j.pop('poses');print(json.dumps(j,indent=2))
assert j['layers']==6 and j['thickness_mm']==1.6
# The upstream joined-solver ROI is fixed; don't use it if any dielectric lies outside it.
x,y,X,Y=j['bounds_mm'];assert x>=82 and y>=99 and X<=191 and Y<=201
PY
fem(){ env -u PYTHONPATH -u LD_LIBRARY_PATH "$FP" "$@"; }; cd "$TB_EXACT";python3 hardware/tidyboard/tools/host_copper.py "$B" "$W/host.json.gz"
(for a in .075 .30; do fem "$R/manufacturing/size25/six/host.py" "$W/host.json.gz" "$W/geometry.json" "$W/host-$a.json" "$a"; done) >"$W/host.log" 2>&1 & h=$!
cd "$REL"; for f in joined_power shared_ground; do python3 "exploration/relief/$f.py" export "$B" "$W/$f.json.gz"; done
(for a in .15 .30; do fem exploration/relief/joined_power.py solve "$W/joined_power.json.gz" "$W/pack-$a.json" "$a";done) >"$W/pack.log" 2>&1 & p=$!
(for a in .075 .15; do fem exploration/relief/shared_ground.py solve "$W/shared_ground.json.gz" "$W/coupled-$a.json" "$a";done) >"$W/coupled.log" 2>&1 & g=$!
wait "$h";wait "$p";wait "$g"

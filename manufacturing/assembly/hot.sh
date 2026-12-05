#!/usr/bin/env bash
set -eu
cd "$(git rev-parse --show-toplevel)"; W=${FREE_WORK:-$PWD/.git/free-work}; export TMPDIR=$W/tmp; source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; B=$W/hardware/tidyboard/tidyboard.kicad_pcb; T=hardware/tidyboard/tools
: "${FEM_PY:?Python with Shapely2, SciPy, NumPy, triangle}"; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 "$T/host_copper.py" "$B" "$W/host.json.gz"; mkdir -p "$W/hot"
python3 - "$W/host.json.gz" <<'PY'
import gzip,json,sys
p=sys.argv[1];d=json.load(gzip.open(p)); # include all power terminals, never clip off moved J611
xy=[v[2] for v in d['pins'].values()];d['roi_mm']=[min(113,min(x for x,y in xy)-4),min(68,min(y for x,y in xy)-4),max(178,max(x for x,y in xy)+4),max(163,max(y for x,y in xy)+4)];print('sheet domain:',d['roi_mm']);
with gzip.open(p,'wt') as f:json.dump(d,f,separators=(',',':'))
PY
for p in ${PITCH:-.30 .075}; do for m in ${MODE:-distributed stress}; do (args=(); [[ $m != distributed ]] || args+=(--distributed); PYTHONPATH='' "$FEM_PY" "$T/host_fem.py" "$W/host.json.gz" "$W/hot/$m$p.json" "$p" "${args[@]}") ; done; done

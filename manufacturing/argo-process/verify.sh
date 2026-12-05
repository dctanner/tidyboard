#!/usr/bin/env bash
# Usage: verify.sh PCB.kicad_pcb NEW_OUTPUT_DIR [--original-cached]
# No network requests, uploads, GUI, plot-origin shifts or input file writes.
set -euo pipefail
: "${CAM_PYTHON:?Set CAM_PYTHON to a Python with gerbonara==1.6.3, shapely==2.2.0}"
[[ $# == 2 || ( $# == 3 && "$3" == --original-cached ) ]] || exit 64
b=$(realpath "$1"); sch=${b%.kicad_pcb}.kicad_sch; test -f "$b" && test -f "$sch"; o=$(realpath -m "$2"); mkdir "$o"; mkdir "$o/cam" "$o/tmp"; export TMPDIR="$o/tmp"; s=$(dirname "$(realpath "$0")")
. "$HOME/.local/share/seeed-kicad-mcp/env.sh"
kicad-cli version | tee "$o/kicad.version"; grep -q '^10\.' "$o/kicad.version"
sha256sum "$b" "$sch" >"$o/inputs.sha256"
drc=(--refill-zones); plot=(--check-zones)
if [[ $# == 3 ]]; then
  [[ $(git hash-object "$b") == 43c232bb46da771381e632cfec7941f3e192342f ]] || { echo 'Not the pinned original board' >&2; exit 65; }
  drc=(); plot=()
fi
python3 "$s/source.py" "$b" >"$o/source.json"
kicad-cli sch export netlist --format kicadxml -o "$o/netlist.xml" "$sch"
d=0; e=0
kicad-cli pcb drc "${drc[@]}" --schematic-parity --format json --exit-code-violations -o "$o/drc.json" "$b" || d=$?
kicad-cli sch erc --format json --exit-code-violations -o "$o/erc.json" "$sch" || e=$?
[[ ( $d == 0 || $d == 5 ) && ( $e == 0 || $e == 5 ) ]] || exit 66
kicad-cli pcb export gerbers "${plot[@]}" -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$o/cam" "$b"
kicad-cli pcb export drill --excellon-separate-th -o "$o/cam" "$b"
"$CAM_PYTHON" "$s/plot_check.py" "$o/cam" "$o/source.json" >"$o/plots.json"
(cd "$o" && sha256sum cam/* >cam.sha256); sha256sum --check "$o/inputs.sha256"
python3 - "$o" "$d" "$e" <<'PY'
from pathlib import Path
import sys,json
o=Path(sys.argv[1]); get=lambda f:json.loads((o/f).read_text()); d=get('drc.json'); e=get('erc.json'); p=get('plots.json');s=get('source.json');
summary=dict(drc=len(d['violations']),unconnected=len(d['unconnected_items']),schematic_parity=len(d['schematic_parity']),erc=sum(len(x['violations']) for x in e['sheets']),process_blocks=p['blocks'],copper_layers=s['copper_layers'],explicit_stackup=s['explicit_stackup']);text=json.dumps(summary,indent=2);print(text);(o/'summary.json').write_text(text+'\n');print('Local screen only. Independent CAM net continuity, exact stack/coupon, assembly, fit, heat and physical gates still required.')
sys.exit(1 if any(int(i) for i in sys.argv[2:]) or p['blocks'] or s['copper_layers']!=6 or not s['explicit_stackup'] else 0)
PY

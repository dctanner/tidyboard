#!/usr/bin/env bash
# From checkout root. Private non-production scratch. Zero here only means a reproducible *rejection*.
set -euo pipefail
source exploration/eight-core/env.sh
export PYTHONPATH="$PYTHONPATH:$PWD/manufacturing/size25:$PWD/manufacturing/viable"; umask 077
T=$(realpath -m "${1:?new external workdir}"); [[ ! -e $T && $T != "$PWD"/* ]]; mkdir -p "$T"; cp -a hardware/exact95 "$T/project"
for x in outputs carrier battery guard usb-argo servo; do ln -s "$PWD/hardware/$x" "$T/$x"; done
B=$T/project/tidyboard.kicad_pcb; rm "$B"; python3 review/size25-select/combine.py "$B" "$T/routing.json"
python3 review/size25-select/return_stitch.py "$B" "$T/stitches.json"
python3 review/size25-select/trim.py "$B" "$T/trim.json"
cmp hardware/exact95/tidyboard.kicad_dru "$T/project/tidyboard.kicad_dru"
python3 - "$T/project/tidyboard.kicad_pro" <<'PY'
import sys,json
ref=json.load(open('hardware/exact95/tidyboard.kicad_pro')); p=json.load(open(sys.argv[1])); assert ref['board']['design_settings']==p['board']['design_settings'] and ref['erc']==p['erc'] and ref['net_settings']==p['net_settings']
PY
rc=0; bash manufacturing/size25/gate.sh "$B" "$T/gate" || rc=$?; echo "$rc" >"$T/gate.rc"; [[ $rc != 0 && ! -e $T/gate/gate.json ]]
rc=0; python3 manufacturing/size25-eight-functional/failed_films.py "$B" "$T/gate" "$T/forensics.json" || rc=$?; echo "$rc" >"$T/forensics.rc"; [[ $rc == 2 && -s $T/forensics.json ]]

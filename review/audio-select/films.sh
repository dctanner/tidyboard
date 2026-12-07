#!/usr/bin/env bash
# Disk-backed private scratch; do not import plots/bitmaps/STEP into Git. Offline regression gate, not production qualification.
set -eu
W=$(realpath -m "${1:?external new scratch dir}"); test ! -e "$W";mkdir -p "$W/films" "$W/src/hardware";source review/compact-bias/env.sh;cp -a hardware/audio-select "$W/src/hardware/";for lib in lowz-select carrier battery servo outputs usb-argo guard;do ln -s "$PWD/hardware/$lib" "$W/src/hardware/$lib";done;B="$W/src/hardware/audio-select/tidyboard.kicad_pcb";sha256sum "$B" >"$W/identity";kicad-cli version >"$W/tool-version"
for mode in saved refill;do flags=();[[ $mode != refill ]] || flags+=(--refill-zones);kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations "${flags[@]}" --format json -o "$W/$mode.json" "$B";done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "${B%.*}.kicad_sch";kicad-cli sch export netlist --format kicadxml -o "$W/pins.xml" "${B%.*}.kicad_sch"
python3 - "$W" <<'PY'
import csv,sys,xml.etree.ElementTree as E
from pathlib import Path
w=Path(sys.argv[1]);pins={(z.get('ref'),z.get('pin')):n.get('name').replace('/','{slash}') if n.get('name').startswith('unconnected-(') else n.get('name') for n in E.parse(w/'pins.xml').findall('.//nets/net') for z in n};base={tuple(row[:2]):row[2] for row in list(csv.reader(open('review/lowz-select/evidence/expected.csv')))[1:]};diff={k:(v,pins.get(k)) for k,v in base.items() if pins.get(k)!=v};assert diff=={('J105','1'):('GPIO19','J105_WS'),('J105','2'):('GPIO20','J105_RX'),('J105','3'):('GPIO21','J105_TX'),('J105','6'):('GPIO18','J105_CLK')},diff
with open(w/'expected.csv','w') as f:q=csv.writer(f);q.writerow(['assembled_ref','pad','assembled_pcb_net']);q.writerows([a,b,c] for (a,b),c in sorted(pins.items()))
PY
python3 review/audio-select/logic.py "$W/pins.xml" > "$W/logic.json"
python3 review/audio-select/idle.py "$W/pins.xml" "${B%/*}" > "$W/idle.json"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B";kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B"
python3 review/compact-route/register_native.py "$B" "$W/films" > "$W/register.json";python3 manufacturing/size25/cam_audit.py "$W/films" "$W/expected.csv" "$W/partitions.json" > "$W/film.log"
# Both established can checkers retrieve their input at one literal path. Provide the audio board ONLY in this private verification directory, assert identity before invoking.
rm "$W/src/hardware/lowz-select";ln -s audio-select "$W/src/hardware/lowz-select";cmp "$W/src/hardware/lowz-select/tidyboard.kicad_pcb" "$B";python3 review/lowz-select/can-films.py "$W" "$W/cans";python3 review/lowz-select/fr-films.py "$W" "$W/cans";python3 review/audio-select/mic_film.py "$W";sha256sum -c "$W/identity"

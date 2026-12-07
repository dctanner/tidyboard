#!/usr/bin/env bash
# From repo root: bash review/lowz-select/verify-cam.sh "$PWD/.git/new-lowz/cam2"
set -eu
W=$(realpath -m "${1:?}"); test ! -e "$W";mkdir -p "$W/films" "$W/src/hardware";source review/compact-bias/env.sh
cp -a hardware/lowz-select "$W/src/hardware/"; for lib in carrier battery servo outputs usb-argo guard;do ln -s "$PWD/hardware/$lib" "$W/src/hardware/$lib";done
B="$W/src/hardware/lowz-select/tidyboard.kicad_pcb"; sha256sum "$B" > "$W/identity";kicad-cli version
for mode in saved refill;do extra=(); if [[ $mode = refill ]];then extra+=(--refill-zones); fi;kicad-cli pcb drc --severity-all --schematic-parity --exit-code-violations "${extra[@]}" --format json -o "$W/$mode.json" "$B";done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "${B%.*}.kicad_sch";kicad-cli sch export netlist --format kicadxml -o "$W/pins.xml" "${B%.*}.kicad_sch"
python3 - "$W" <<'PY'
import csv,sys,xml.etree.ElementTree as E,subprocess,json,gzip,collections
from pathlib import Path
w=Path(sys.argv[1]);a=E.parse(w/'pins.xml');want={('C560','1'):'+PACK_RUN',('C560','2'):'GND',('C561','1'):'S_PRE',('C561','2'):'GND',('C562','1'):'+PACK_RUN',('C562','2'):'GND'};added={}
def erc(tree):return collections.Counter((v['severity'],v['type'],v['description'],tuple(sorted(i['description']for i in v['items']))) for s in tree['sheets'] for v in s['violations'])
assert erc(json.load((w/'erc.json').open()))==erc(json.load(gzip.open('review/compact-bias/evidence/erc.json.gz')))
for net in a.findall('./nets/net'):
 for z in list(net):
  key=z.get('ref'),z.get('pin')
  if key in want:added[key]=net.get('name');net.remove(z)
assert added==want;a.write(w/'unchanged.xml');subprocess.run(['python3','review/compact-bias/expected.py',w/'unchanged.xml',w/'expected.csv'],check=True)
with (w/'expected.csv').open('a')as f:csv.writer(f).writerows([r,p,n]for (r,p),n in want.items())
PY
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B";kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B";
python3 review/compact-route/register_native.py "$B" "$W/films" > "$W/register.json"; python3 manufacturing/size25/cam_audit.py "$W/films" "$W/expected.csv" "$W/partitions.json" > "$W/film.log";python3 hardware/tidyboard/tools/process_holes.py "$B" >"$W/holes.json";python3 manufacturing/size25/process_cam.py "$W/films" "$W/holes.json" >"$W/features.json";python3 review/exact95/process_screen.py "$B" "$W" > "$W/process.json";python3 hardware/tidyboard/tools/fit_paths.py "$B" --cm5-bounds /var/tmp/fit-close/cm5bounds.json >"$W/fit.json";sha256sum -c "$W/identity"

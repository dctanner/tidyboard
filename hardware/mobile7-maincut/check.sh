#!/usr/bin/env bash
# Inspection only. Never programs, connects or orders hardware.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=${CUT_WORK:-$(mktemp -d "${XDG_CACHE_HOME:-$HOME/.cache}/cut-check-XXXXXXXX")}; export CUT_WORK=$W; mkdir -p "$W"; echo "scratch: $W"
PY=${CAD_PYTHON:-/usr/bin/python3}; export PYTHONDONTWRITEBYTECODE=1
if [[ ${1:-check} == rebuild ]]; then "$PY" "$D/tools/capture.py"; "$PY" "$D/tools/layout.py" new; "$PY" "$D/tools/layout.py" finish; fi
kicad-cli sch erc --format json --severity-all --exit-code-violations -o "$W/erc.json" "$D/maincut.kicad_sch"
kicad-cli pcb drc --format json --severity-all --schematic-parity --exit-code-violations -o "$W/drc.json" "$D/maincut.kicad_pcb"
"$PY" "$D/tools/verify.py" "$W"
for f in bounds joins geometry; do cmp "$D/evidence/$f.json" "$W/$f.json"; done
cc -std=c11 -Wall -Wextra -Werror -O2 "$D/firmware/test.c" -o "$W/test-governor"; "$W/test-governor"
avr-gcc -std=c11 -Wall -Wextra -Werror -mmcu=attiny84a -Os "$D/firmware/main.c" -o "$W/governor.elf"; avr-size "$W/governor.elf"; avr-objcopy -O ihex -R .eeprom "$W/governor.elf" "$W/governor.hex"; cmp "$D/firmware/maincut.hex" "$W/governor.hex"
mkdir -p "$W/film"; kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts -o "$W/film" "$D/maincut.kicad_pcb"; kicad-cli pcb export drill -o "$W/film/" "$D/maincut.kicad_pcb"
python3 - "$W/film" <<'PY'
from pathlib import Path
import sys,re
p=Path(sys.argv[1]);layers=list(p.glob('*_Cu.*'));assert len(layers)==6 and all('M02*' in f.read_text() for f in layers);dr=(p/'maincut.drl').read_text();assert 'M30' in dr and '0.300' in dr
holes={(round(float(x),4),round(float(y),4)) for x,y in re.findall(r'^X(-?[\d.]+)Y(-?[\d.]+)$',dr,re.M)};assert len(holes)==62
for centre,sign,net in [(10,1,'RUN_IN'),(10,-1,'RUN_OUT'),(30,1,'FIVE_IN'),(30,-1,'FIVE_OUT')]:
    wanted={(round(centre+sign*d,4),y) for d in (5.3,6.1,6.9) for y in (-3.1,-4.4)};assert wanted<=holes
    for f in [*p.glob('*F_Cu.*'),*p.glob('*B_Cu.*'),*p.glob('*In1_Cu.*'),*p.glob('*In4_Cu.*')]:
        text=f.read_text();assert f'%TO.N,{net}*%' in text
        for x,y in wanted:assert f'X{round(x*1e6)}Y{round(y*1e6)}D03*' in text,(f,x,y)
assert '%TO.C,U940*%' in (p/'maincut-F_Paste.gtp').read_text() and '%TO.C,R956*%' in (p/'maincut-B_Paste.gbp').read_text()
print('PASS six copper films, 62 PTH; 24 current stitches matched to flashes on F/In1/In4/B and Excellon; front/back component paste; inspection only')
PY

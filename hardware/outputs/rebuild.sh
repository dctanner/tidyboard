#!/bin/bash
# Requires KiCad 10 (CLI + pcbnew) and Freerouting CLI 2.6.0. No downloads.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .work
: "${FREEROUTING_CLI:=freerouting-cli}"
python3 lands.py
for n in "$@"; do
 python3 capture.py "$n"
 kicad-cli sch export netlist --format kicadxml -o .work/$n.xml "$n/$n.kicad_sch"
 python3 layout.py "$n" new
 # Inner 1 reserved reference plane; rule values in micrometres.
 python3 - "$n" <<'PY'
import sys,pathlib
p=pathlib.Path('.work')/(sys.argv[1]+'.dsn');p.write_text(p.read_text().replace('(layer In1.Cu\n      (type signal)','(layer In1.Cu\n      (type power)').replace('(clearance 200)','(clearance 150)'))
PY
 rm -f .work/$n.ses
 "$FREEROUTING_CLI" -de "$(realpath .work/$n.dsn)" -do "$(realpath .work)/$n.ses" -mp 12 -mt 1 > .work/$n-route.log 2>&1
 python3 layout.py "$n" finish
 kicad-cli sch erc -o .work/$n-erc.rpt "$n/$n.kicad_sch"
 kicad-cli pcb drc --schematic-parity -o .work/$n-drc.rpt "$n/$n.kicad_pcb"
done

#!/bin/bash
# Register the exact charger-only board; does not overwrite prior assembly evidence.
set -eu
P=$(realpath "${1:?compact-bias registered assembly}"); W=$(realpath -m "${2:?fresh private output}"); test ! -e "$W";mkdir -p "$W"; source review/compact-bias/env.sh
python3 - "$P" "$W" <<'PY'
import sys
from pathlib import Path
p=Path('review/lowz-select/assembly.py');s=p.read_text();old='03f69d6187d06cda9abeff551627899f72d70b100fbc32ed4f797fd07813f0fe';assert s.count(old)==1;exec(compile(s.replace(old,'9c2a43bf30cfe42a3568ee9ab0d5dbfbd71156204d900a57d8272f1bd9c55b24'),str(p),'exec'))
PY
bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb export step --no-board-body -o "$W/native-all.step" "$W/assembled.kicad_pcb" >"$W/step.log" 2>&1
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" review/lowz-select/fit.py "$W" >"$W/solid.json"

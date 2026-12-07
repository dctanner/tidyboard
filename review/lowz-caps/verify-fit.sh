#!/usr/bin/env bash
# Repo root; arg 1 exact private baseline assembly dir, arg 2 new external scratch dir.
set -eu
P=$(realpath "${1:?}");W=$(realpath -m "${2:?}");test ! -e "$W";mkdir -p "$W"; . review/compact-bias/env.sh;python3 review/lowz-caps/assembly.py "$P" "$W"; bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb export step --no-board-body -o "$W/native-all.step" "$W/assembled.kicad_pcb" >"$W/step.log" 2>&1;env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" review/lowz-caps/fit.py "$W" >"$W/fit-summary.json"

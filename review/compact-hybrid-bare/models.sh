#!/bin/bash
set -euo pipefail
umask 077;W=$(realpath -m "${1:?new private model directory}");test ! -e "$W";mkdir -p "$W";source review/compact-hybrid-bare/env.sh;D=review/compact-hybrid-bare;python3 "$D/assembly.py" "$W";cli=(bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb);"${cli[@]}" export step --no-board-body -o "$W/native-all.step" "$W/assembled.kicad_pcb" >"$W/step.log" 2>&1
for spec in top:0,0,0:top bottom:0,0,0:bottom bottom:32,0,-22:angled;do IFS=: read -r side angles name <<<"$spec";"${cli[@]}" render --width 1280 --height 960 --quality high --background opaque --light-camera .4 --light-side .38 --light-top .65 --light-bottom .65 --side "$side" --rotate "$angles" --zoom .92 -o "$W/$name.png" "$W/assembled.kicad_pcb" >"$W/$name.log" 2>&1;done
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" "$D/solid.py" "$W" >"$W/solid.json";

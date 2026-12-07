#!/usr/bin/env bash
# Final native placement with original fitted covered/CM5 assembly, never redistribute private STEP or pixel data.
set -eu
P=$(realpath "${1:?private baseline fit2}");W=$(realpath -m "${2:?new disk scratch}");test ! -e "$W";mkdir -p "$W";source review/compact-bias/env.sh;M=$W
cli=(bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb)
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" review/audio-select/fit_check.py "$M" envelope
python3 review/audio-select/fit_overlay.py "$P" "$M";"${cli[@]}" export step --no-board-body -o "$M/native-all.step" "$M/assembled.kicad_pcb" >"$M/export.log" 2>&1
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" review/audio-select/fit_check.py "$M" >"$M/solid.json"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" review/lowz-select/profile.py "$P" "$M" >"$M/profile.log" 2>&1
for side in top bottom;do "${cli[@]}" render --width 1280 --height 960 --quality high --background transparent --light-camera .4 --light-side .38 --light-top .65 --light-bottom .65 --side "$side" --rotate 32,0,-22 --zoom .58 -o "$M/angled-$side.png" "$M/assembled.kicad_pcb" >"$M/angled-$side.log" 2>&1;done

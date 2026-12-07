#!/usr/bin/env bash
# Private LOCAL data. Same orthographic XZ datum/profile camera in profile.py for both assemblies.
set -eu
export W=$(realpath "$1"); source review/compact-bias/env.sh; M="$W/fit2"; cli=(bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb)
for side in top bottom;do "${cli[@]}" render --width 1280 --height 960 --quality high --background transparent --light-camera .4 --light-side .38 --light-top .65 --light-bottom .65 --side "$side" --rotate 32,0,-22 --zoom .58 -o "$M/angled-$side.png" "$M/assembled.kicad_pcb" >"$M/angled-$side.log" 2>&1;done
env -u PYTHONPATH -u LD_LIBRARY_PATH /usr/bin/python3 review/lowz-select/views-margin.py "$M"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" review/lowz-select/profile.py "$2" "$M"

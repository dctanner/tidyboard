#!/bin/bash
set -euo pipefail
W=$(realpath -m "${1:?new scratch}");test ! -e "$W";mkdir -p "$W";source review/compact-hybrid-bare/env.sh;D=review/compact-hybrid-bare;B=hardware/compact-first-bay/tidyboard.kicad_pcb;mode=${2:?hot or feed};dens=(.075 .15);[[ $mode != feed ]] || dens=(.15 .30);python3 "$D/$mode.py" export "$B" "$W/native.gz";for d in "${dens[@]}";do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" "$D/$mode.py" solve "$W/native.gz" "$W/$d.json" "$d";done

#!/usr/bin/env bash
set -eu
export W=$(realpath "$1"); source review/compact-bias/env.sh
for h in compact-bias lowz-select;do python3 review/lowz-select/thermal.py export "hardware/$h/tidyboard.kicad_pcb" "$W/local-$h.gz";for den in .075 .15;do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" review/lowz-select/thermal.py solve "$W/local-$h.gz" "$W/local-$h$den.json" "$den";done;done

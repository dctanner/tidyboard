#!/bin/bash
set -euo pipefail
export W=$(realpath "${1:?private work root}");t=${2:?receipt suffix};H=review/compact-hybrid-bare;source "$H/env.sh";B=hardware/compact-first-bay/tidyboard.kicad_pcb;C=$W/cam$t;M=$W/fit$t
python3 "$H/source.py" "$W/hot$t/.075.json" "$W/source$t.json";python3 "$H/orient.py" "$M";python3 "$H/cost.py" "$M/bom/bom-per-ref.csv" /var/tmp/parts-close/db/parts-fts5.db "$W/cost$t.json";
python3 manufacturing/size25/six/surfaces.py "$C/films" "$B" >"$C/surfaces.json";python3 manufacturing/size25/six/shoes.py "$B" "$C/fit.json" >"$C/shoes.json";python3 manufacturing/si/artwork.py /var/tmp/compact-first-selected/new-bay/films "$C/films" >"$C/artwork.json";
for ref in size25-six compact-first-bay;do k=$ref;[[ $ref = size25-six ]] || k=$t; p=$W/copper-$k.gz;python3 "$H/local_thermal.py" export "hardware/$ref/tidyboard.kicad_pcb" "$p";for a in .075 .15; do name=$W/thermal$k$a.json;[[ $ref != size25-six ]] || name=$W/thermal-size25-six$a.json;env -u LD_LIBRARY_PATH -u PYTHONPATH "$FEM" "$H/local_thermal.py" solve "$p" "$name" "$a";done;done
until test -s "$M/solid.json";do sleep 5;done
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" "$H/mate.py" "$M" "$W/mate$t.json" & m=$!;env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" "$H/cooling.py" "${ARGO_SINK:-$HOME/.cache/tidyboard-nest-recovery-F2TKbt/argo-carrier-src/Argo CM5 Heatsink.step}" "$M" "$W/cool$t.json";wait "$m";python3 "$H/collect.py" "$W" "$t";

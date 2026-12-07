#!/usr/bin/env bash
# Additional independent geometry and process screens. CAM and private all-fitted STEP must exist.
set -eu
export W=$(realpath "$1"); source review/compact-bias/env.sh; D=review/lowz-select; C="$W/cam2"; M="$W/fit2"; B=hardware/lowz-select/tidyboard.kicad_pcb
python3 "$D/bom.py" "$W/bom"; python3 "$D/orient.py" "$M"; python3 "$D/libraries.py" "$W"; python3 "$D/land.py" "$W" >"$W/lands.json"; python3 "$D/corners.py" >"$W/corners.json"
"$HOME/.local/share/seeed-kicad-mcp/runtime/bin/python" manufacturing/minsize/selected/mcp_stats.py "$B" >"$W/mcp.json"
python3 "$D/alternative-fit.py" "$W" >"$W/alternative-fit.json"
python3 manufacturing/size25/six/shoes.py "$B" "$C/fit.json" >"$C/shoes.json"
python3 review/compact-route/heat.py "$B" "$C/films" >"$C/heat.json" & t=$!
python3 manufacturing/size25/six/surfaces.py "$C/films" "$B" >"$C/surfaces.json" & s=$!
mkdir -p "$W/basefilms"; kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu -o "$W/basefilms" hardware/compact-bias/tidyboard.kicad_pcb
python3 manufacturing/si/artwork.py "$W/basefilms" "$C/films" >"$C/artwork.json" & a=$!; wait "$s"; wait "$t"; wait "$a"
python3 review/compact-bias/source.py "$W/hot.12.json" "$W/source.json"
for s in lips mate cooling;do case $s in lips) set -- "$M" "$C/shoes.json" "$W/lips.step";; mate) set -- "$M" "$W/mate.json";; cooling) set -- "${ARGO_SINK:-$HOME/.cache/tidyboard-nest-recovery-F2TKbt/argo-carrier-src/Argo CM5 Heatsink.step}" "$M" "$W/cooling.json";; esac; scr="$D/$s.py"; test -f "$scr" || scr="review/compact-bias/$s.py";env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" "$scr" "$@" >"$W/$s.log"; done

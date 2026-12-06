#!/usr/bin/env bash
# From repo root. Rebuild the corrected native and qualification directly from the routed predecessor; this remains a negative engineering trial.
set -euo pipefail;source exploration/eight-core/env.sh
w=$(realpath -m "${1:?new disk-backed path under .git}");[[ $w == "$PWD/.git/"* && ! -e $w ]];mkdir -p "$w";D=$PWD/exploration/eight-core/jlc08161h;export CORE8_STACK=JLC08161H-3313 CORE8_PROJECT=$w/project CORE8_EVIDENCE=$w/check
cp -a hardware/exact95 "$w/project";for x in carrier outputs usb-argo guard battery servo;do ln -s "$PWD/hardware/$x" "$w/$x";done
python3 "$D/apply.py" "$CORE8_PROJECT/tidyboard.kicad_pcb";cmp "$D/tidyboard.kicad_pcb" "$CORE8_PROJECT/tidyboard.kicad_pcb"; rc=0;bash exploration/eight-core/check.sh "$CORE8_EVIDENCE" || rc=$?;[[ $rc == 1 && -s $CORE8_EVIDENCE/cam.json ]];python3 "$D/../source_compare.py";python3 "$D/../sections8.py";python3 manufacturing/size25/register.py "$CORE8_PROJECT/tidyboard.kicad_pcb" "$CORE8_EVIDENCE/films" >"$CORE8_EVIDENCE/register.json";python3 "$D/coupon.py" "$CORE8_PROJECT/tidyboard.kicad_pcb" "$CORE8_EVIDENCE";python3 "$D/test_named.py" "$CORE8_EVIDENCE";exit "$rc"

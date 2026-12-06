#!/usr/bin/env bash
# Separate DRC diagnostic status from production release. Never turn a DRC/CAM failure into acceptance.
set -eu
source exploration/eight-core/env.sh
W=${1:?new output directory}; W=$(realpath -m "$W"); test ! -e "$W"; mkdir -p "$W/films" "$W/tmp";export TMPDIR=$W/tmp
case ${CORE8_STACK:-JLC08161H-3313} in
 JLC08161H-3313) h=$PWD/.git/jlc-core/project; N=exploration/eight-core/jlc08161h/tidyboard.kicad_pcb; A=exploration/eight-core/jlc08161h/audit.py;;
 retired-custom) h=$PWD/.git/core-work/project; N=exploration/eight-core/unverified/tidyboard.kicad_pcb; A=exploration/eight-core/eightfilms.py;;
 *) exit 64;;
esac
H=$(realpath "${CORE8_PROJECT:-$h}"); B=$H/tidyboard.kicad_pcb
cmp "$B" "$N"; [[ $(kicad-cli version) == 10.0.8 ]];sha256sum "$B" > "$W/source.sha256"
for phase in saved refill; do opts=(); [[ $phase == saved ]] || opts+=(--refill-zones); (rc=0; kicad-cli pcb drc "${opts[@]}" --severity-all --schematic-parity --format json --exit-code-violations -o "$W/$phase.json" "$B" || rc=$?; echo "$rc" >"$W/$phase.rc") & done
(kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "$H/tidyboard.kicad_sch" >"$W/erc.log") &
(kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,In5.Cu,In6.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B" && kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B" && python3 "$A" "$B" "$W") >"$W/artwork.log" 2>&1 &
(bo=${CM5_BOUNDS:-/var/tmp/fit-close/cm5bounds.json}; [[ $(sha256sum "$bo"|cut -c1-64) == 345cff9ebe01c9bf778234ca0ff8c0e0393abf292c1c7974a1dbd810b9327cd8 ]];python3 hardware/tidyboard/tools/fit_paths.py "$B" --cm5-bounds "$bo" >"$W/fit.json"; python3 manufacturing/minsize/selected/panel.py "$B" >"$W/panel.json") &
wait
# A nonzero exit is mandatory for this incomplete checkpoint even when manufacturing images exist.
python3 - "$W" <<'PY'
import sys,json
from pathlib import Path
w=Path(sys.argv[1]);rd=lambda n:json.loads((w/n).read_text());d=rd('saved.json');q=rd('refill.json');a=rd('cam.json');print([(len(k['violations']),len(k['unconnected_items']),len(k['schematic_parity'])) for k in (d,q)]);sys.exit(int(any(d[k] or q[k] for k in ('violations','unconnected_items','schematic_parity')) or not a['all_single_pure']))
PY

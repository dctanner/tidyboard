#!/usr/bin/env bash
# Replay the complete selected geometry locally from the pinned joined ECO; never overwrite the reviewed native.
set -euo pipefail
cd "$(dirname "$0")/../../.."; H=hardware/tidyboard; D=manufacturing/minsize/selected; B=$H/tidyboard.kicad_pcb
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
W=$(realpath -m "${1:?new empty disk-backed directory in this checkout}"); [[ ! -e $W ]]; mkdir -p "$W"/{base,pack,hybrid,compact,selected}; export TMPDIR="$W"
for dir in base pack hybrid compact; do cp "$H/tidyboard.kicad_dru" "$H/tidyboard.kicad_pro" "$W/$dir"; done
git show "d2847e3:$B" > "$W/base/tidyboard.kicad_pcb"
python3 "$D/pack_seam.py" "$W/base/tidyboard.kicad_pcb" "$W/pack/tidyboard.kicad_pcb"
python3 "$H/tools/densify.py" --packed "$W/pack/tidyboard.kicad_pcb" "$W/hybrid/tidyboard.kicad_pcb"
python3 "$D/interlock.py" "$W/hybrid/tidyboard.kicad_pcb" "$W/compact/tidyboard.kicad_pcb"
python3 "$D/minimize.py" "$W/compact/tidyboard.kicad_pcb" "$W/selected/tidyboard.kicad_pcb" --method angled > "$W/search.json"
sha256sum "$W"/{base,pack,hybrid,compact,selected}/tidyboard.kicad_pcb; cmp "$W/selected/tidyboard.kicad_pcb" "$B"; echo 'PASS: byte-identical selected native PCB'

#!/usr/bin/env bash
# Compare a routed placement-only candidate to the exact FC8A harness-fuse pin
# population, not to itself. No exemptions or changes to native checked rules.
set -euo pipefail
B=$(realpath "$1"); W=$(realpath -m "$2"); test ! -e "$W"; mkdir -p "$W"/{films,tmp}; BASE=hardware/size25-six/tidyboard.kicad_pcb; test "$(sha256sum "$BASE" | cut -d' ' -f1)" = fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TMPDIR="$W/tmp" OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/manufacturing/size25:$PYTHONPATH:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages:$PWD/hardware/tidyboard/tools"; test "$(kicad-cli version)" = 10.0.8
sha256sum "$B" > "$W/board.sha256"
for d in saved refill; do args=(); test "$d" = saved || args+=(--refill-zones); kicad-cli pcb drc --severity-all --schematic-parity "${args[@]}" --format json -o "$W/$d.json" "$B"; done
kicad-cli sch erc --severity-all --format json -o "$W/erc.json" "${B%.kicad_pcb}.kicad_sch"
kicad-cli sch export netlist --format kicadxml -o "$W/pins.xml" "${B%.kicad_pcb}.kicad_sch"
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$W/films" "$B"; kicad-cli pcb export drill --excellon-separate-th -o "$W/films" "$B"
python3 manufacturing/size25/population.py "$BASE" > "$W/expected.csv"; python3 review/compact-route/register_native.py "$B" "$W/films" > "$W/register.json"; python3 manufacturing/size25/cam_audit.py "$W/films" "$W/expected.csv" "$W/partitions.json" | tee "$W/film.log"
python3 hardware/tidyboard/tools/process_holes.py "$B" > "$W/holes.json"; python3 manufacturing/size25/process_cam.py "$W/films" "$W/holes.json" > "$W/features.json"; python3 review/exact95/process_screen.py "$B" "$W" > "$W/process.json"; python3 hardware/tidyboard/tools/fit_paths.py "$B" --cm5-bounds /var/tmp/fit-close/cm5bounds.json > "$W/fit.json"; python3 manufacturing/size25/paths.py "$B" --mux > "$W/paths.json"; python3 manufacturing/minsize/selected/panel.py "$B" > "$W/panel.json"; sha256sum -c "$W/board.sha256"
python3 review/compact-route/verify.py "$BASE" "$B" "$W" > "$W/proof.json"

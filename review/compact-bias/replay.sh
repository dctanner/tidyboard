#!/usr/bin/env bash
# Offline, inspection only. Do not overwrite plots, working sources, or committed evidence.
set -euo pipefail; umask 077
W=$(realpath -m "${1:?one NEW private output path outside the checkout}"); [[ "$W" != "$PWD" && "$W" != "$PWD"/* && ! -e "$W" ]]; mkdir -m 700 -p "$W"; D=review/compact-bias
# Isolate even KiCad's optional .prl writes. Use committed project + repository libraries/tools, not untracked GUI state or a prior CAM directory.
git diff --quiet HEAD -- hardware/compact-bias review/compact-bias || { echo 'commit or discard local selected-project changes before replay' >&2; exit 2; }
mkdir "$W/src"; git archive HEAD hardware/compact-bias hardware/size25-six hardware/compact-first-bay hardware/carrier hardware/battery hardware/servo hardware/outputs hardware/guard hardware/usb-argo hardware/tidyboard/tools review/compact-bias review/harness-fuse review/compact-power review/compact-route review/exact95 manufacturing vendor/argo-v2 | tar -x -C "$W/src"; cd "$W/src"
B=hardware/compact-bias/tidyboard.kicad_pcb; test "$(sha256sum "$B" | cut -d' ' -f1)" = 3c86722b557f1884ef71759fcf28bfdc8a7883137e9f35340b10590256b0212a
bash "$D/cam.sh" "$W/cam1"
bash "$D/sim.sh" "$W/hot1" hot
bash "$D/sim.sh" "$W/feed1" feed
bash "$D/models.sh" "$W/fit1"
bash "$D/post.sh" "$W" 1
python3 -B "$D/index.py" "$W"
python3 -B "$D/verify.py" --evidence "$W/evidence" --private "$W" 1
printf 'Inspection evidence only: %s/evidence — fabrication and powered use refused.\n' "$W"

#!/usr/bin/env bash
# Offline, inspection only. Do not overwrite plots, working sources, or committed evidence.
set -euo pipefail; umask 077
W=$(realpath -m "${1:?one NEW private output path outside the checkout}"); [[ "$W" != "$PWD" && "$W" != "$PWD"/* && ! -e "$W" ]]; mkdir -m 700 -p "$W"; D=review/compact-bias
# Isolate even KiCad's optional .prl writes. Use committed project + repository libraries/tools, not untracked GUI state or a prior CAM directory.
git diff --quiet HEAD -- hardware/compact-bias review/compact-bias || { echo 'commit or discard local selected-project changes before replay' >&2; exit 2; }
mkdir "$W/src"; git archive HEAD hardware manufacturing review vendor/argo-v2 | tar -x -C "$W/src"; cd "$W/src"
B=hardware/compact-bias/tidyboard.kicad_pcb; test "$(sha256sum "$B" | cut -d' ' -f1)" = 3c86722b557f1884ef71759fcf28bfdc8a7883137e9f35340b10590256b0212a
pids=(); bash "$D/cam.sh" "$W/cam1" >"$W/cam.log" 2>&1 & pids+=($!); bash "$D/sim.sh" "$W/hot1" hot >"$W/hot.log" 2>&1 & pids+=($!); bash "$D/sim.sh" "$W/feed1" feed >"$W/feed.log" 2>&1 & pids+=($!); bash "$D/models.sh" "$W/fit1" >"$W/models.log" 2>&1 & pids+=($!); fail=0; for pid in "${pids[@]}"; do wait "$pid" || fail=1; done; ((fail==0)) || { echo "Failed inspection stage; see $W/*.log" >&2; exit 1; }
bash "$D/post.sh" "$W" 1
python3 -B "$D/index.py" "$W"
python3 -B "$D/verify.py" --evidence "$W/evidence" --private "$W" 1
printf 'Inspection evidence only: %s/evidence — fabrication and powered use refused.\n' "$W"

#!/usr/bin/env bash
# From repo root, $1 private scratch; single-threaded BLAS. Two mesh densities per solver.
set -eu
export W=$(realpath -m "$1"); source review/compact-bias/env.sh
B=hardware/lowz-select/tidyboard.kicad_pcb
run(){ local script=$1 stem=$2 fine=$3 coarse=$4; python3 "$script" export "$B" "$W/$stem.gz"; for area in "$fine" "$coarse";do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" "$script" solve "$W/$stem.gz" "$W/$stem$area.json" "$area"; done; }
run review/lowz-select/feed.py feed .12 .30 >"$W/feed.log" 2>&1 & feed=$!
run review/compact-bias/hot.py hot .12 .30 >"$W/hot.log" 2>&1 & hot=$!
run review/lowz-select/fr-loop.py fr-loop .12 .30 >"$W/fr-loop.log" 2>&1 & reservoir=$!
wait "$feed"; wait "$hot"; wait "$reservoir"

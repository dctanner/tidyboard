#!/usr/bin/env bash
# Existing low-Z DC and land-local thermal screens on THIS board's repour. Never a powered test.
set -eu
export W=$(realpath -m "${1:?private new directory}"); test ! -e "$W";mkdir -p "$W";source review/compact-bias/env.sh;B=hardware/audio-select/tidyboard.kicad_pcb
run(){ local script=$1 stem=$2 fine=$3 coarse=$4; python3 "$script" export "$B" "$W/$stem.gz";for area in "$fine" "$coarse";do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" "$script" solve "$W/$stem.gz" "$W/$stem$area.json" "$area";done; }
AUDIO_MESH=feed run review/audio-select/mesh.py feed .12 .30 >"$W/feed.log" 2>&1 & a=$!;run review/compact-bias/hot.py hot .12 .30 >"$W/hot.log" 2>&1 & b=$!;AUDIO_MESH=fr-loop run review/audio-select/mesh.py fr-loop .12 .30 >"$W/fr-loop.log" 2>&1 & c=$!;run review/lowz-select/thermal.py thermal .075 .15 >"$W/thermal.log" 2>&1 & d=$!;rc=0;for pid in $a $b $c $d;do wait "$pid" || rc=1;done;exit $rc

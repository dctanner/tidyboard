#!/usr/bin/env bash
# One control per invocation; no historical project or evidence is written.
set -euo pipefail; umask 077
id=${1:?base bay inc power hybrid}; W=$(realpath -m "${2:?new private output outside checkout}"); test ! -e "$W"; [[ "$W" != "$PWD"/* ]]; mkdir -p "$W"; D=review/compact-bias; source "$D/env.sh"
args=(); case "$id" in base) p=size25-six;; bay) p=compact-first-bay;; inc) p=compact-first-bay-increment;; power) p=compact-power; args=(--compact-hybrid);; hybrid) p=compact-hybrid; args=(--compact-hybrid);; *) exit 2;; esac
B=hardware/$p/tidyboard.kicad_pcb; root="$PWD"; if [[ $id = hybrid ]]; then root=$(realpath "${3:?072d238 comparison checkout}"); fi
python3 -B "$D/compare_hot.py" export "$root/$B" "$W/hot.gz" "${args[@]}"
for den in .075 .15; do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" "$D/compare_hot.py" solve "$W/hot.gz" "$W/hot$den.json" "$den" "${args[@]}"; done
# The hybrid commit adds mappings for its physical U500 pins to this historical feed tool.
python3 -B "$root/review/compact-power/feed.py" export "$root/$B" "$W/feed.gz" "${args[@]}"
for den in .15 .30; do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" "$root/review/compact-power/feed.py" solve "$W/feed.gz" "$W/feed$den.json" "$den" "${args[@]}"; done

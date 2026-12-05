#!/usr/bin/env bash
# Work on a new isolated full project, never overwrite the selected board.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"; which=${1:?stepped, retained or four-tangent}; W=$(realpath -m "${2:?NEW private directory}"); [[ ! -e $W ]] || exit 2
case "$which" in stepped) sha=a48ac12ef80c8bafe6c6caaa40350683b1d926f414828810bab21735cdee8e6b;; retained) sha=f382c1782905cd6ce0ce8eb4a6917b054cbf7cebf17e3d420de90c9b90d86ba0;; four-tangent) sha=b9c2f31e0d702f28d38896af2d82d8c3157200ec1137d83994c6d5ae1b1c27ca;; *) exit 64;; esac
D=manufacturing/assembly/alternatives/$which; umask 077; mkdir -p "$W"; cp -a hardware "$W/"; H="$W/hardware/tidyboard"; gzip -dc "$D/inspection.kicad_pcb.gz" >"$H/tidyboard.kicad_pcb"; if [[ -f $D/tidyboard.kicad_dru ]]; then cp "$D/tidyboard.kicad_dru" "$H/"; fi; printf '%s  %s\n' "$sha" "$H/tidyboard.kicad_pcb" | sha256sum -c -; rm -r "$H/checks/consolidated"; cp -r "$D" "$H/checks/$which-alternative"; printf 'Comparison only: %s/tidyboard.kicad_pro. Do not use historical or consolidated outputs for this PCB.\n' "$H"

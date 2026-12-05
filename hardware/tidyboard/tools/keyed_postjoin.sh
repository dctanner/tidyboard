#!/usr/bin/env bash
# Apply only after joined_parts, gct_port, rated_caps and final_returns have run.
# MUTATES native board, two sheets, masters, and symbol table; no global settings/DRC exceptions.
set -euo pipefail
[[ ${1:-} == --apply && -n ${2:-} ]] || { echo 'usage: keyed_postjoin.sh --apply NEW_DISK_WORKDIR' >&2; exit 2; }
w=$(realpath -m "$2"); mkdir "$w"; export TMPDIR="$w" PYTHONDONTWRITEBYTECODE=1; cd "$(dirname "$0")/.."; source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; b=tidyboard.kicad_pcb
python3 tools/keyed_eco.py; python3 tools/keyed_legends.py
kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$w/cam" "$b"; kicad-cli pcb export drill --excellon-separate-th -o "$w/cam" "$b"
python3 tools/process_holes.py "$b" >"$w/holes.json"; python3 tools/process_cam.py "$w/cam" "$w/holes.json" >"$w/features.json"; python3 tools/keyed_caps.py "$w/features.json"

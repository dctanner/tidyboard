#!/usr/bin/env bash
# Destructive regeneration ONLY in a disposable clean worktree; refuse to replace reviewed CAD accidentally.
set -eu
[[ ${1:-} == --disposable-worktree ]] || { echo 'Use in a fresh detached worktree with --disposable-worktree' >&2; exit 2; }
cd "$(dirname "$0")/.."; [[ -z $(git status --porcelain) && -z $(git branch --show-current) ]] || exit 3
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export PYTHONDONTWRITEBYTECODE=1
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
rm -rf TidyJoined.pretty TidyProcess.pretty
python3 tools/compose.py
python3 tools/fit_close.py tidyboard.kicad_pcb "$w/fit.kicad_pcb"; cp ../carrier/carrier.kicad_dru "$w/fit.kicad_dru"
python3 tools/process_close.py "$w/fit.kicad_pcb" "$w/post.kicad_pcb"; cp "$w/post.kicad_pcb" tidyboard.kicad_pcb; cp "$w/post.kicad_dru" tidyboard.kicad_dru
python3 tools/process_library.py tidyboard.kicad_pcb
python3 tools/joined_parts.py; python3 tools/gct_port.py; python3 tools/joined_bank.py; python3 tools/rated_caps.py; python3 tools/final_returns.py; python3 tools/host_eco.py
python3 tools/verify.py
kicad-cli pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations tidyboard.kicad_pcb -o "$w/drc.rpt"

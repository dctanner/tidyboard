#!/usr/bin/env bash
# Destructive only in a clean DETACHED disposable worktree. Reapply four native ECOs to the pinned joined release, not to their plotted snapshots.
set -euo pipefail
cd "$(dirname "$0")/../../.."; [[ ${1:-} == --disposable-worktree && -z $(git status --porcelain) && -z $(git branch --show-current) ]] || exit 2
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export PYTHONDONTWRITEBYTECODE=1
python3 -c 'import pcbnew,gerbonara,shapely; assert gerbonara.__version__=="1.6.3" and shapely.__version__=="2.2.0"'
H=hardware/tidyboard; T=$H/tools; B=$H/tidyboard.kicad_pcb; w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
for name in tidyboard.kicad_pcb usb31.kicad_sch usb-argo-lib.kicad_sym io.kicad_sch service.kicad_sch cm5.kicad_sch sym-lib-table; do git show "dbadf3a:$H/$name" >"$H/$name"; done
python3 "$T/host_eco.py"; python3 "$T/pack_eco.py"; python3 "$T/keyed_eco.py"; python3 "$T/keyed_legends.py"; python3 "$T/si_eco.py" "$B" "$w/post.kicad_pcb"; cp "$w/post.kicad_pcb" "$B"
python3 "$T/joined_host_feeds.py"; kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste -o "$w/cam" "$B"; kicad-cli pcb export drill --excellon-separate-th -o "$w/cam" "$B"
python3 "$T/process_holes.py" "$B" >"$w/holes.json"; python3 "$T/process_cam.py" "$w/cam" "$w/holes.json" >"$w/features.json"; python3 "$T/keyed_caps.py" "$w/features.json"; python3 "$T/verify.py"; kicad-cli pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations "$B" -o "$w/drc.txt"; sha256sum "$B"

#!/usr/bin/env bash
# Local only. The temporary module-removed view removes a MODEL, not any copper, post or keepout.
set -euo pipefail
cd "$(dirname "$0")/../.."; H=hardware/tidyboard; R=review/selected; W=$(mktemp -d "$PWD/.git/selected-render.XXXXX"); trap 'rm -rf "$W"' EXIT
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TMPDIR="$W" KICAD_CONFIG_HOME="$W/cfg" PYTHONDONTWRITEBYTECODE=1 KICAD10_3DMODEL_DIR=${KICAD10_3DMODEL_DIR:-/usr/share/kicad/3dmodels}; mkdir -p "$KICAD_CONFIG_HOME/10.0/colors"; printf '{"meta":{"name":"user","version":6}}\n' >"$KICAD_CONFIG_HOME/10.0/colors/user.json"
B=$H/tidyboard.kicad_pcb
render(){ name=$1; board=$2; shift 2; bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb render --width 1500 --height 1250 --quality high --background opaque "$@" -o "$R/$name.png" "$board"; }
render top "$B" --side top; render bottom "$B" --side bottom; render angled "$B" --rotate '35,0,24'; render connectors "$B" --side top --zoom 2.7 --pivot ' -2.6,3.7,0'; render pack-connectors "$B" --side top --zoom 2.3 --pivot '3.6,-3.4,0'
ln -s "$PWD/$H/mechanical" "$W/mechanical"; python3 - "$B" "$W/module-out.kicad_pcb" <<'PY'
import sys,pcbnew as k
b=k.LoadBoard(sys.argv[1]);m=b.FindFootprintByReference('MODULE1').Models();assert len(m)==1;m.clear();assert k.SaveBoard(sys.argv[2],b,True)
PY
render module-removed "$W/module-out.kicad_pcb" --side bottom; (cd "$R" && sha256sum *.png) >"$R/images.sha256"

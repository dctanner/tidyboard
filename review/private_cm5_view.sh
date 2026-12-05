#!/usr/bin/env bash
# Optional extra view: real manufacturer CM5R5 local STEP in place of the explicitly labelled envelope.
set -eu
[[ $# == 1 ]] || exit 64
p=$(cd "$(dirname "$0")" && pwd); d="$p/../hardware/tidyboard"; tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export KICAD_CONFIG_HOME="$tmp/config" KICAD10_3DMODEL_DIR=/usr/share/kicad/3dmodels; mkdir -p "$KICAD_CONFIG_HOME/10.0/colors"; printf '{"meta":{"name":"user","version":6}}\n' >"$KICAD_CONFIG_HOME/10.0/colors/user.json"
cp "$d/tidyboard.kicad_pcb" "$tmp/base.kicad_pcb"; ln -s "$d/mechanical" "$tmp/mechanical"; python3 "$d/tools/cm5_preview.py" "$tmp/base.kicad_pcb" "$1" "$tmp/local.kicad_pcb"
bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb render --width 1600 --height 1250 --quality high --background opaque --side bottom --zoom 2.5 --pivot ' -3.8,3.3,0' -o "$p/cm5r5-native.png" "$tmp/local.kicad_pcb"

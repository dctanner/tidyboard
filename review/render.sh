#!/usr/bin/env bash
# KiCad native ray tracer. Run from any directory. No CAD edits.
set -eu
p=$(cd "$(dirname "$0")" && pwd); d="$p/../hardware/tidyboard"; cfg=$(mktemp -d); trap 'rm -rf "$cfg"' EXIT
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export KICAD_CONFIG_HOME="$cfg" KICAD10_3DMODEL_DIR=${KICAD10_3DMODEL_DIR:-/usr/share/kicad/3dmodels}; mkdir -p "$cfg/10.0/colors"; printf '{"meta":{"name":"user","version":6}}\n' >"$cfg/10.0/colors/user.json"
# Relocatable KiCad 10 still looks under /usr for plugins; do not mix host v9 plugins with v10.
cli=(bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli)
render(){ name=$1; shift; "${cli[@]}" pcb render --width 1800 --height 1600 --quality high --background opaque "$@" -o "$p/$name.png" "$d/tidyboard.kicad_pcb"; }
render top --side top
render bottom --side bottom
render angled --rotate '35,0,24'
render sockets --side bottom --zoom 2.7 --pivot ' -3.8,3.3,0'
render connectors --side top --zoom 3.0 --pivot ' -3.0,4.8,0'

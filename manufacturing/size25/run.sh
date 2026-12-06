#!/usr/bin/env bash
# Usage: run.sh CANDIDATE.kicad_pcb BOM.csv OFFICIAL_CM5R5.step PRIVATE_WORK PRIVATE_CACHE 'LABEL'
# FETCH=1 allows hash-pinned catalog downloads (read only). No output inside checkout.
set -euo pipefail
[[ $# == 6 ]] || { echo 'board bom CM5 work cache label required' >&2; exit 64; }
A=$(cd "$(dirname "$0")" && pwd); D=$(cd "$A/../../review/render-assets" && pwd); B=$(realpath "$1"); BOM=$(realpath "$2"); CM5=$(realpath "$3"); W=$(realpath -m "$4"); CACHE=$(realpath -m "$5"); LABEL=$6
ROOT=$(cd "$D/../.." && pwd); for dir in "$W" "$CACHE"; do [[ "$dir/" != "$ROOT/"* && "$dir" != / ]] || { echo 'private scratch outside checkout required' >&2; exit 64; }; done
[[ ! -e "$W" ]] || { echo 'work must be NEW to prevent stale proofs' >&2; exit 64; }; umask 077; mkdir -p "$W/tmp" "$W/cfg/10.0/colors" "$CACHE"; export TMPDIR="$W/tmp" KICAD_CONFIG_HOME="$W/cfg" XDG_CACHE_HOME="$W/cache" PYTHONDONTWRITEBYTECODE=1
printf '{"meta":{"name":"user","version":6}}\n' > "$KICAD_CONFIG_HOME/10.0/colors/user.json"
CAD_PYTHON=${CAD_PYTHON:-$HOME/.local/share/uv/tools/print-check-toolkit/bin/python}; [[ -x "$CAD_PYTHON" ]] || { echo 'set CAD_PYTHON to isolated build123d 0.11.1 Python' >&2; exit 64; }; CAD_PYTHON=$(realpath -s "$CAD_PYTHON")
# On this host native PCB bindings/CLI 10.0.8 are isolated from the CAD Python.
if [[ -f "$HOME/.local/share/seeed-kicad-mcp/env.sh" ]]; then source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TB_KI; fi
[[ $(kicad-cli version) == 10.0.8 ]] || { echo 'requires checked KiCad 10.0.8' >&2; exit 65; }
export KICAD10_3DMODEL_DIR=${KICAD10_3DMODEL_DIR:-/usr/share/kicad/3dmodels}; args=(); [[ ${FETCH:-0} != 1 ]] || args+=(--fetch)
python3 "$A/overlay.py" --board "$B" --bom "$BOM" --cm5 "$CM5" --work "$W" --cache "$CACHE" "${args[@]}"
python3 "$D/polarity.py" --work "$W"
cadpy(){ env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD_PYTHON" "$@"; }
cadpy "$D/sample_contacts.py" --work "$W" --cache "$CACHE" --lib "$KICAD10_3DMODEL_DIR"; python3 "$D/check_contacts.py" --work "$W"
pre=(); if [[ -n ${TB_KI:-} && $TB_KI != /usr ]]; then pre=(bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d); fi
"${pre[@]}" kicad-cli pcb export step --no-board-body -o "$W/native-all.step" "$W/assembled.kicad_pcb" > "$W/native-export.log" 2>&1
cadpy "$D/verify_native.py" --step "$W/native-all.step" --work "$W"
cadpy "$A/interference.py" "$W" > "$W/solid-fit.json"
read -r x y X Y < <(python3 -c 'import json,sys;print(*json.load(open(sys.argv[1]))["outline"]["bounds_mm"])' "$W/fresh-fab/register.json")
cadpy "$ROOT/manufacturing/assembly/installed.py" "$W/native-all.step" "$W/native-proof.json" "$W/fresh-fab/fit.json" "$x" "$y" "$X" "$Y" > "$W/installed.json"
export PYTHONPATH="${PYTHONPATH:-}:${CAD_SITE:-$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages}"
python3 "$A/mechanical.py" "$B" "$W/fresh-fab/register.json" "$W/solid-fit.json" "$W/installed.json" > "$W/populated-panel.json"
python3 "$D/render.py" --work "$W" --label "$LABEL"
printf 'Private results: %s/images/images.json\n' "$W"

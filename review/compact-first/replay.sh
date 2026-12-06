#!/usr/bin/env bash
# Offline reproducibility on the pinned workstation. New scratch only, never recipient CAD.
set -euo pipefail
umask 077
D=review/compact-first
W=$(realpath -m "${1:?new private output directory outside checkout}")
[[ "$W" != "$PWD" && "$W" != "$PWD/"* && ! -e "$W" ]] || { echo 'require new private output path' >&2; exit 1; }
mkdir -p "$W"; source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TB_KI PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export KICAD_CONFIG_HOME="$W/cfg" XDG_CACHE_HOME="$W/cache" TMPDIR="$W/tmp"; mkdir -p "$TMPDIR"
export PYTHONPATH="$PWD/hardware/tidyboard/tools:$PWD/manufacturing/size25:$PYTHONPATH:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages"
FEM=${FEM_PYTHON:-$HOME/.cache/tidyboard-finish95-fteLjc/relief/.git/closure/fem-venv/bin/python}; CAD=${CAD_PYTHON:-$HOME/.local/share/uv/tools/print-check-toolkit/bin/python}
export FEM_SNAP_MM=.0001 FEM_BARREL_MM=.018
for vp in base:size25-six bay:compact-first-bay inc:compact-first-bay-increment power:compact-power; do
 v=${vp%%:*}; proj=${vp#*:}; b=hardware/$proj/tidyboard.kicad_pcb; c=$W/new-$v; sel=review/harness-fuse/bom/selections.csv
 if [[ $v = power ]]; then
   bash review/compact-power/cam.sh "$c"; sel=/var/tmp/pwrcf/fit6/selections.csv
   python3 -B hardware/tidyboard/tools/process_holes.py "$b" >"$c/holes.json"
   python3 -B manufacturing/size25/process_cam.py "$c/films" "$c/holes.json" >"$c/features.json"
   python3 -B review/exact95/process_screen.py "$b" "$c" >"$c/process.json"
 else bash review/compact-route/check.sh "$b" "$c"; fi
 python3 -B manufacturing/final/reconcile.py --board "$b" --sch "${b%.*}.kicad_sch" --selections "$sel" --out "$W/bom-$v"
 python3 -B review/compact-route/heat.py "$b" "$c/films" >"$W/$v-heat.json"
 for a in hot feed; do
   k=host; ds=(.075 .15); if [[ $a = feed ]]; then k=feed; ds=(.15 .30); fi
   python3 -B review/compact-power/$a.py export "$b" "$W/$v-$k.gz"
   for den in "${ds[@]}"; do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" review/compact-power/$a.py solve "$W/$v-$k.gz" "$W/$v-$k$den.json" "$den"; done
 done
 name=$v; [[ $v != inc ]] || name=bay-increment
 env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" "$D/fit.py" "$name" "$W/fit-$name.json"
done
python3 -B "$D/views.py" "$W/fitted"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" "$D/cooling.py" "${ARGO_SINK:-$HOME/.cache/tidyboard-nest-recovery-F2TKbt/argo-carrier-src/Argo CM5 Heatsink.step}" "$W/cooling.json"
python3 -B "$D/collect.py" "$W" "$W/evidence"; cp "$W"/fit-*.json "$W/cooling.json" "$W/fitted/views.json" "$W/evidence/"
printf 'Inspection only; private fresh results: %s\n' "$W"

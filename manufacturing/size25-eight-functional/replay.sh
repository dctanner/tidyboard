#!/usr/bin/env bash
# Rebuild the native trial from exact95 into a NEW disk directory. A matching rejected layout is still a rejection.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd);R=$(cd "$D/../.." && pwd);cd "$R";W=$(realpath -m "${1:?new empty disk work directory}");test ! -e "$W";umask 077;mkdir -p "$W/tmp";source "$HOME/.local/share/seeed-kicad-mcp/env.sh";export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 TMPDIR="$W/tmp" PYTHONPATH="${PYTHONPATH:-}:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages:$R/manufacturing/size25:$R/manufacturing/argo-process:$R/hardware/tidyboard/tools";test "$(kicad-cli version)" = 10.0.8
for lib in carrier battery servo outputs usb-argo guard;do ln -s "$R/hardware/$lib" "$W/$lib";done
cp -a hardware/exact95 "$W/seed";B="$W/seed/tidyboard.kicad_pcb";python3 "$D/build.py" "$D/compact.poses" "$B" "$W/seed.json";test "$(sha256sum "$B"|cut -d' ' -f1)" = b1610d5a9e7c8b5cbb1e91b4fb902959d7eda59f86bd9fa5b3be5ea61ac92d6e
for n in 6 8; do cp -a "$W/seed" "$W/mask$n";F="$W/mask$n/tidyboard.kicad_pcb";extra=0;[[ $n == 6 ]] || extra=1;python3 "$D/crossings.py" "$F" "$F" "$W/cross$n.json" "$extra";done
cp -a "$W/mask6" "$W/actual6";python3 "$D/ablation.py" "$W/mask6/tidyboard.kicad_pcb" "$W/actual6/tidyboard.kicad_pcb";B="$W/mask8/tidyboard.kicad_pcb";python3 "$D/power.py" "$B" "$W/hot.json";python3 "$D/heal.py" "$B" "$W/heal.json";python3 "$D/host.py" "$B" "$W/host.json"
# Engineering rework uses the rejected pre-dock board's freshly registered drill and metal coordinates; never reuse an old film. Each complete gate is still run and must fail.
for stage in predock final;do
 rc=0;bash manufacturing/size25/gate.sh "$B" "$W/$stage" >"$W/$stage.log" 2>&1 || rc=$?;test "$rc" -ne 0;test -s "$W/$stage/register.json";test ! -f "$W/$stage/gate.json"
 if [[ $stage == predock ]];then python3 "$D/docks.py" "$B" "$W/$stage/register.json" "$W/docks.json";fi
done
cmp "$B" hardware/eight-functional/tidyboard.kicad_pcb
bash "$D/diagnose.sh" "$B" "$W/final" # must exit 2: inspection only

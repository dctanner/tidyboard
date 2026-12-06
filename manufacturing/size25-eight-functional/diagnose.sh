#!/usr/bin/env bash
# Read-only forensic completion on a fresh gate.sh output. NEVER returns success for this lane's unresolved board; does not substitute for any release, fit or render gate.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd);ROOT=$(cd "$D/../.." && pwd);cd "$ROOT";B=$(realpath "${1:?candidate}");W=$(realpath "${2:?new gate output with native register}");test -s "$W/register.json";test ! -e "$W/gate.json";test ! -e "$W/forensics.json";umask 077
source "$HOME/.local/share/seeed-kicad-mcp/env.sh";export TMPDIR="$W/tmp" OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="${PYTHONPATH:-}:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages:$ROOT/manufacturing/size25:$ROOT/manufacturing/argo-process:$ROOT/hardware/tidyboard/tools"
python3 "$D/exchange.py" "$B" "$W/inspection.dsn.gz" > "$W/exchange.json"
rc=0;python3 "$D/failed_films.py" "$B" "$W" "$W/forensics.json" > "$W/forensics.log" || rc=$?;test "$rc" = 2
python3 "$D/envelope.py" "$B" "$W" "$D/exact95-fitted-boxes.json" > "$W/physical.json"
python3 manufacturing/minsize/selected/panel.py "$B" >"$W/panel.json"
python3 hardware/tidyboard/tools/process_holes.py "$B" >"$W/holes.json"
prc=0;python3 manufacturing/size25/process_cam.py "$W/films" "$W/holes.json" >"$W/features.json" || prc=$?;test "$prc" = 1;python3 -c 'import json,sys;assert json.load(open(sys.argv[1]))["issues"]' "$W/features.json"
python3 "$D/measure.py" "$B" "$W" >"$W/summary.json"
sha256sum -c "$W/board.sha256"
echo 'REJECTED. No verified single board available from this lane.';exit 2

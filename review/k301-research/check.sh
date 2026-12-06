#!/usr/bin/env bash
# Offline historical-control regression. No hardware access, no supplier contact.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); root=$(git -C "$here" rev-parse --show-toplevel)
# shellcheck disable=SC1091
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export PYTHONDONTWRITEBYTECODE=1
if ! python3 -c 'from shapely import union_all' 2>/dev/null; then
  export PYTHONPATH="${PYTHONPATH:-}:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages"
fi
w=$(mktemp -d -p "${SCRATCH_DISK:-/var/tmp}" k301-screen-XXXXXXXX); trap 'rm -rf "$w"' EXIT
python3 "$here/contact_screen.py" --out "$w/contact.json"
cmp "$w/contact.json" "$here/contact-estimate.json"
# Replays historical documents even when this tool is incorporated in a later branch.
board="$w/tidyboard.kicad_pcb"; git -C "$root" show 6556828:hardware/size25-six/tidyboard.kicad_pcb > "$board"
proof="$w/proof"; mkdir "$proof"
for r in gate.json partitions.json.gz saved.json refill.json;do git -C "$root" show "6556828:review/harness-fuse/proof/$r" > "$proof/$r";done
python3 "$here/net_gate.py" --control --board "$board" --proof "$proof" --out "$w/lands.json"
# K301 pads may be returned in a different order by another KiCad build: pin/net/X/Y are still required.
python3 - "$w/lands.json" "$here/control-land-film.json" <<'PY'
import json,sys
rows=[json.load(open(f)) for f in sys.argv[1:]]
for r in rows:r['pads'].sort()
if rows[0]!=rows[1]:raise RuntimeError('land/CAM control divergent')
PY
expect_fail(){ local code=$1;shift; set +e; "$@" >"$w/rejection.log" 2>&1; local rc=$?;set -e; if [[ $rc != "$code" ]];then echo "unexpected status $rc (wanted $code): $*" >&2;exit 1;fi; }
expect_fail 2 python3 "$here/contact_screen.py" --require-release
expect_fail 1 python3 "$here/net_gate.py" --board "$board" --proof "$proof"
python3 - "$proof" <<'PY'
import json,gzip,sys,pathlib
p=pathlib.Path(sys.argv[1])/'partitions.json.gz';d=json.load(gzip.open(p)); c=next(c for c in d['components'] if ['K301','11']in c['pins']);c['labels']=['/battery/RUN'];p.write_bytes(gzip.compress(json.dumps(d).encode()))
PY
expect_fail 1 python3 "$here/net_gate.py" --control --board "$board" --proof "$proof"
grep -Eq 'short or split|CAM island/pin mismatch' "$w/rejection.log"
python3 "$here/site.py" --historical-board "$board" --out "$w/site.json"
cmp "$w/site.json" "$here/site-projection.json"
echo 'PASS: NC continuous-current category and duty evidence; historical transfer pin/film & site replay; bad NC categories, mirroring, swapped throws, missing/split islands, stale candidate and release demand rejected. Inspection only.'

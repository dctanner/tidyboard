#!/usr/bin/env bash
# Read-only; put native reports on disk. A passing preservation check is not release DRC.
set -euo pipefail
cd "$(dirname "$0")"
if [[ -f "$HOME/.local/share/seeed-kicad-mcp/env.sh" ]]; then . "$HOME/.local/share/seeed-kicad-mcp/env.sh"; fi
export TMPDIR="${TMPDIR:-/var/tmp}"
out="${1:-$(mktemp -d "$TMPDIR/argo-preserve.XXXXXX")}"
mkdir -p "$out"
out="$(realpath "$out")"
kicad-cli version
run_native() {
    local status=0
    "$@" || status=$?
    if [[ $status != 0 && $status != 5 ]]; then exit "$status"; fi
    printf '%s native exit: %s\n' "$3" "$status"
}
run_native kicad-cli sch erc --format json --exit-code-violations -o "$out/carrier.erc.json" carrier.kicad_sch
run_native kicad-cli pcb drc --refill-zones --schematic-parity --format json --exit-code-violations -o "$out/carrier.drc.json" carrier.kicad_pcb
python3 check_interfaces.py --csv "$out/cm5-pads.csv"
cmp cm5-pads.csv "$out/cm5-pads.csv"
python3 check_retention.py "$out/carrier.drc.json"
python3 - "$out/carrier.erc.json" <<'PY'
import json, sys
from collections import Counter
report=json.load(open(sys.argv[1]))
v=[d for sheet in report['sheets'] for d in sheet['violations']]
assert Counter(d['type'] for d in v)=={'power_pin_not_driven':2,'isolated_pin_label':52},v
print('Standalone ERC: 2 external-supply/return driver errors; 52 single-pin labels. Verify actual sources and USB/servo endpoint wiring after integration.')
PY
printf 'Reports: %s. For release, both native exit codes must be zero.\n' "$out"

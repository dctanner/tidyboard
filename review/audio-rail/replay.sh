#!/usr/bin/env bash
# Run from repository root. Caller supplies a NEW directory on local disk, not /tmp or tmpfs.
set -eu
export W=$(realpath -m "${1:?supply a new private disk directory}");test ! -e "$W";mkdir -p "$W"
case "$(stat -f -c %T "$W")" in tmpfs|ramfs) echo 'disk scratch required' >&2; exit 1;; esac
export TMPDIR="$W/tmp"; mkdir -p "$TMPDIR"; source review/compact-bias/env.sh; export PYTHONHASHSEED=0
D=review/audio-rail; [[ $(kicad-cli version) == 10.0.8 ]]
python3 "$D/identity.py"; python3 "$D/export.py" "$W" >"$W/export.log" 2>&1
for area in .12 .30; do
 for s in reduce solve; do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" "$D/$s.py" "$W" "$area";done
done
python3 "$D/check.py" "$W" > "$W/receipt.json"; cmp "$D/receipt.json" "$W/receipt.json"
python3 "$D/loads.py" --total-A .22934 --amp-A .120
if python3 "$D/loads.py" --total-A .26574 --amp-A .220 >"$W/negative.log" 2>&1; then echo 'excessive local load accepted' >&2;exit 1;fi
grep -q 'outside conditional' "$W/negative.log"
if python3 "$D/loads.py" --total-A .55527 --amp-A .110 >"$W/aggregate-negative.log" 2>&1; then exit 1;fi
grep -q 'outside conditional' "$W/aggregate-negative.log"
python3 review/audio-select/verify.py >"$W/original-gates.log"; echo 'PASS: signed geometry/controls, joint DC boxes, overlap, excessive-local and aggregate negatives. No powered claim.'

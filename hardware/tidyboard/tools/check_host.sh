#!/usr/bin/env bash
# Read-only toward native CAD; bulky inputs/intermediates stay on disk in this checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
: "${HOST_SIM_PYTHON:?set HOST_SIM_PYTHON to Python with the pinned scientific dependencies in HOST-ECO.md}"
w=.work/host-check
mkdir -p "$w"; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 TMPDIR="$PWD/$w"
python3 tools/host_copper.py tidyboard.kicad_pcb "$w/copper.json.gz"
for variant in coarse full; do
  area=.30; [[ "$variant" == full ]] && area=.075
  "$HOST_SIM_PYTHON" tools/host_fem.py "$w/copper.json.gz" "$w/$variant.json" "$area"
done
python3 tools/test_host_corners.py "$w/full.json" "$w/coarse.json" "$@" | tee "$w/corners.json"

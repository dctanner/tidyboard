# Local recheck

> **Frozen pre-harness revision `bdc0f75f`.** The links, old BOM/renders, body/insert and service-hatch requirements below apply only in a checkout of commit `2272dff`. They do not describe the current board. [Active harness-fuse ECO](../harness-fuse/README.md).

Start in this checkout at the project root. Use a new, private, disk-backed working directory. Do **not** use production outputs, a mixed-version STEP exporter, or `python -O`. No geometry leaves this machine. Verify hardware files by SHA before doing comparisons. The committed [scalar/identity verifier](verify.py) also works without KiCad/STEP assets.

```bash
set -euo pipefail
umask 077
B=$PWD/hardware/size25-six/tidyboard.kicad_pcb
W=$(mktemp -d /var/tmp/tb-local-check-XXXXXX)
export FEM_PYTHON=$HOME/.cache/tidyboard-finish95-fteLjc/relief/.git/closure/fem-venv/bin/python
export CAD_PYTHON=$HOME/.local/share/uv/tools/print-check-toolkit/bin/python
export CAD_SITE=$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages
export CAM_SITE=$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export PYTHONPATH="$PYTHONPATH:$PWD/hardware/tidyboard/tools"
A=manufacturing/size25; D=review/size25-select
bash "$A/gate.sh" "$B" "$W/cam"
FEM_BARREL_MM=.018 bash "$A/power.sh" "$B" "$W/cam/gate.json" "$W/power"
FETCH=0 bash "$A/run.sh" "$B" review/size25-six/bom/bom-per-ref.csv \
  /var/tmp/fit-close/cm5vendor/CM5R5-3dsteps.step "$W/model" /var/tmp/model-coverage/cache \
  'bdc0f75f | six Cu engineering inspection | DO NOT BUILD'
python3 -B "$A/compare_revision.py" "$B" "$W/cam" "$W/model" "$W/power"
python3 -B "$D/details.py" "$W/model" "$W/details"
KICAD_CONFIG_HOME="$W/model/cfg" XDG_CACHE_HOME="$W/model/cache" TMPDIR="$W/model/tmp" \
  bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d \
  kicad-cli pcb export step --include-pads --include-soldermask --include-silkscreen --cut-vias-in-body \
    -o "$W/model/fitted-board.step" "$W/model/assembled.kicad_pcb"
# Optional negative engineering experiment, NEW work directory below W:
bash "$D/try-combined.sh" "$W/rejected-eight"
```

`run.sh` itself compiles another independent same-revision CAM gate; no imported six-layer certificate can pass an eight-layer candidate. The full native board remains unmodified. Baseline and rejected functional/core scripts are linked from the comparison. Local branches and SHA pinned there are included as ancestors; the stronger fab versions of `register.py` and `fabstack.py` were retained when merging. All X2, two separate drills, source-ID finishes, assemblies, images and solved copper are independently bound. Sibling model paths, timestamps and labels change byte hashes; do not identify boards by overlay SHA or translate such byte changes into dimensions. Fresh files receive their own hashes. Replay the *delivered* `combined/REJECTED-native.kicad_pcb.gz` in an isolated copy of `hardware/exact95` with original project/rules and its sibling libs to test that exact revision; a new routing search can differ with ordering of equivalent native items. A nonzero on `gate.sh` for that open board is mandatory. Only the diagnostic `failed_films.py` continues to count islands; it never grants a pass.

Compiler requirements and cached official source evidence (including legal/provenance limitations): [fab handoff](../../manufacturing/size25/HANDOFF.md), [source model lock](../render-assets/asset-lock.json), [source rights](../../vendor/argo-v2/PROVENANCE.md). For the selected design’s more detailed SI, local support BRep, fuse access and board feed replay see [the native selection study](../size25-six/README.md); no source-rule weakening. The selected rerun uses the full KiCad 10.0.8 CLI/native bindings plus isolated build123d/OCC and Shapely/triangle environments. A previous attempted run overlapped merging the study tools and stopped with a Python syntax error; it issued **no** receipt. Only the post-merge `cam2`, `power2`, `model2` and successful body-export/extra-details outputs are current. No design was uploaded, pushed or ordered.

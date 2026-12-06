# Recheck locally (inspection only)

Use a private disk-backed work directory, full checkout including project libs and known local model cache; no production output, network order or live pack. Never run Python with `-O`. On this workstation the delivered private artifacts live in `/var/tmp/tb-harness-reloc`. `python3 -B review/harness-fuse/verify.py --private /var/tmp/tb-harness-reloc` checks current native PCB/sheets, mechanical, power and drill/film proofs, assembly population, local assembly and pixels. `--release` must refuse. Outputs cannot be interchanged between ECO and frozen input.

```bash
set -euo pipefail; umask 077
W=$(mktemp -d /var/tmp/harness-repeat-XXXXXX); export TMPDIR="$W" PYTHONDONTWRITEBYTECODE=1
B=$PWD/hardware/size25-six/tidyboard.kicad_pcb; A=manufacturing/size25; D=review/harness-fuse
export CAD_PYTHON=$HOME/.local/share/uv/tools/print-check-toolkit/bin/python
export FEM_PYTHON=$HOME/.cache/tidyboard-finish95-fteLjc/relief/.git/closure/fem-venv/bin/python
export CAD_SITE=$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages
export CAM_SITE=$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TB_KI
export PYTHONPATH="$PYTHONPATH:$PWD/hardware/tidyboard/tools"
"$HOME/.local/share/seeed-kicad-mcp/runtime/bin/python" manufacturing/minsize/selected/mcp_stats.py "$B" >"$W/mcp.json"
git show 2272dff:hardware/size25-six/tidyboard.kicad_pcb > "$W/before.kicad_pcb"
python3 "$D/delta.py" "$W/before.kicad_pcb" "$B" >"$W/native-delta.json"
PYTHONPATH="$PYTHONPATH:$CAD_SITE" python3 "$D/area.py" "$W/before.kicad_pcb" "$B" >"$W/local-area.json"
python3 manufacturing/final/reconcile.py --board "$B" --sch "${B%.*}.kicad_sch" --selections "$D/bom/selections.csv" --out "$W/bom"
cmp "$W/bom/bom-per-ref.csv" "$D/bom/bom-per-ref.csv"
kicad-cli pcb export pos --format csv --units mm --exclude-dnp -o "$W/pos.csv" "$B"
bash "$A/gate.sh" "$B" "$W/cam"
FEM_BARREL_MM=.018 bash "$A/power.sh" "$B" "$W/cam/gate.json" "$W/power"
FETCH=0 bash "$A/run.sh" "$B" "$W/bom/bom-per-ref.csv" /var/tmp/fit-close/cm5vendor/CM5R5-3dsteps.step "$W/model" /var/tmp/model-coverage/cache 'fc8a07c5 | mandatory fused harness | INSPECTION ONLY / DO NOT BUILD'
python3 "$A/compare_revision.py" "$B" "$W/cam" "$W/model" "$W/power" > "$W/comparison.json"
KICAD_CONFIG_HOME="$W/model/cfg" XDG_CACHE_HOME="$W/model/cache" TMPDIR="$W/model/tmp" \
 bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d \
 kicad-cli pcb export step --include-pads --include-soldermask --include-silkscreen --cut-vias-in-body -o "$W/model/fitted-board.step" "$W/model/assembled.kicad_pcb"
```

This ECO has its own SHA-keyed population contract. `population.py` derives the exact authorized pin delta from `all-pins.csv`, independent of the candidate schematic/PCB, not from a net count adjustment. Both the primary and renderer's fresh CAM gates independently check equality of the schematic, native and film partitions to the frozen contract plus this one change. Unrecognized population changes fall through to the stricter original populations and refuse. The harness solve changes only the electrode path that previously crossed an on-board fuse. Inspect both directions, positive and return; external fuse/holder/wire/contact losses are *not* solved by native board FEM. The render asset lock removes the retired placement and unique model, rebinding the freshly reconciled BOM; remaining pad signatures, sources, transforms and fit checks still run. Paths/timestamps affect regenerated output bytes; each run needs its own digests. See [source model/rights notes](../render-assets/README.md). Released-process or qualified-power sign-off is not produced by these scripts.

For the **historical** selection only use a separate checkout of `2272dff`. The original `review/size25-select/verify.py --private /var/tmp/size25-select-bdc0f75f` passes there. The **updated** gate was also run against that original checkout: 322 named islands, 1056 IDs, 779 plated/12 NPTH, original warning set, no substituted ECOnet or render lock. [Frozen control receipt](proof/historical-control-gate.json).

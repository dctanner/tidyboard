# Reproduce / merge without overwriting a receiver

All commands from repo root, disk-backed private scratch with sufficient space. `W` starts empty, no design service uploads. The native article and original dimensioned package assets are tracked; no fabricator-ready or production-certified output is implied. [Source plus derived evidence paths](evidence/index.json).

## Fast frozen merge (preferred)

```bash
export W=$(mktemp -d /var/tmp/fets-replay-XXXXXXXX); source review/compact-bias/env.sh
python3 review/lowz-fets/merge.py hardware/compact-bias hardware/lowz-fets-test
```

First argument may be an independently modified native sibling based on `cc078f3`; second must be a **new, absent sibling directory**. If not based on the exact original byte SHA the receiver **must** have its current `bom-per-ref.csv` (same schema) so other selections won't be overwritten. Freeze checks both revision SHAs. It identifies all additions/edits/deletions by native UUID, demands exact preimages of the changed five footprints (native symbol paths/pose/pads), three removed Q301 inner gate segments, three modified Q301 power segments, two moved native legend objects. Adds 478 segments and 100 through vias with known IDs, not the old board-wide zones. Libraries/assets and five one-line symbol instances have fail-closed preimages. Unrelated source and receiver entities are not replaced. The two pre-existing *identical* duplicated segment entries are not ECO targets; any nonidentical duplicate of a matched native ID is rejected. Pin IDs/nets are not renumbered. Final board is refilled under KiCad10 and all-severity native DRC/parity must exit cleanly **before** publishing the new directory. No bypass/exclusions. Recipe tested on exact parent: identical resulting board SHA `707e7a9b…b887`; repeated application rejected without creating output. Assembler still needs to merge its own README, procurement and integrated signed STEP/film evidence. Don't reuse this lane's model bounds for changed capacitor geometry.

`design.py` is the separate synthesis recipe: constrained to old native FET IDs, old footprint/value, 5 µm former drain location, schematic instance UUID, 2 µm run-taper/drain-jog anchor checks; pinned terminal poses checked against native courtyards and effective copper. Retains board/stack/all other circuitry, places actual new land from `assets/`, explicitly reconnects numbered pins and local mesh, refills; then plots are rechecked. Frozen merge is deliberately stricter (zero tolerance for changed local object text, instead of snapping someone else's route endpoint). All ID conflicts, old layout physically shifted, new in-land/PDN conditions or failed native/merged checks require resolution, not `python -O` or waiving DRCs.

```bash
python3 review/lowz-fets/design.py hardware/compact-bias hardware/fet-synth-test "$W/design.json"
python3 review/lowz-fets/bom.py hardware/fet-synth-test/bom-per-ref.csv
bash review/lowz-fets/cam.sh "$W/finalcam" hardware/lowz-fets/tidyboard.kicad_pcb
"$HOME/.local/share/seeed-kicad-mcp/runtime/bin/python" manufacturing/minsize/selected/mcp_stats.py hardware/lowz-fets/tidyboard.kicad_pcb > "$W/final-mcp.json"
python3 review/compact-route/heat.py hardware/lowz-fets/tidyboard.kicad_pcb "$W/finalcam/films" > "$W/heat.json"
python3 review/lowz-fets/ktt-screen.py > "$W/ktt.json"
```

`cam.sh` invokes independent 1,075-pin original net oracle with only pre-existing bias changes, saved/refill DRC/parity, ERC, X2 registration + copper joined via Excellon, and a postdrill solder/land/cap classification. **For a combined project with additional logical pins, construct a new independent oracle for its deltas rather than skipping this comparison.** The independently registered preflight classified 25 added vias as tented/off-land and all other qualifying overlaps Type VII; final `process.json` no mismatches, no .66 stencil violations. No blind/buried/laser or power flying wires.

## Model and thermal/electrical evidence

`assembly.py` is a private STEP normalization overlay based on hash-checked `/var/tmp/hybrid-selection-dz12OC/promoted/fit1/assembled.kicad_pcb`, source model list and exact fitted bounds. Must have individually resolved legal source assets; do not substitute a nominal board export without the CM5 or vendor models. Input PDFs at TI URLs in index, not vendored. Model authoring (optional rebuild) needs an OCP Python without the system native binding PYTHONPATH; `model.py OUT.step`. Library asset is authored original data, not shortened/scaled TO-220 geometry. For the checked-in article:

```bash
python3 review/lowz-fets/assembly.py "$W/mech"
bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb export step --no-board-body -o "$W/mech/native-all.step" "$W/mech/assembled.kicad_pcb"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" review/lowz-fets/solid.py "$W/mech" > "$W/mech/solid.json"
python3 review/lowz-fets/land.py "$W" > "$W/lands.json"
python3 review/lowz-fets/feed.py export hardware/lowz-fets/tidyboard.kicad_pcb "$W/final-feed.gz"
for pair in fine:.12 coarse:.30; do IFS=: read -r name mesh <<< "$pair"; env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" review/lowz-fets/feed.py solve "$W/final-feed.gz" "$W/feed-$name.json" "$mesh"; done
```

`feed.py` retains the common reference branch table, loads, and solver for independent like-for-like input/return routes, then adds proportional 9/11-A sensitivities; reports physical signed branch drops, 80 °C copper, 90% finished sheet, 18 µm barrel and residual check per connected net. Guard is pinned to this article; extend/retarget for a different candidate and rerun rather than inheriting these results. `evidence.py` additionally matches baseline ERC warnings exactly, requires expected SHAs and complete FEM/DRC/STEP/process receipts, then writes **only** public scalar evidence (do not run on unrelated integrated article). Its private layout expects `final-design.json`, `finalcam/`, `mech/`, `heat.json`, `feed-{fine,coarse}.json`, `final-mcp.json`, and six original vendor PDFs named per its source URL. Excellon G90 warnings, font fallback and duplicate image-handler notices are not electrical failures. Full independence and traveler limits in [decision](README.md).

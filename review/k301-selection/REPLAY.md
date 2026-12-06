# Local inspection — no build or release

From `6556828`, delivery consumed independent `k301/mosfet` **86e28616a73e989055c9a2ddf5050741cd681ce2** and `k301/qualify` **39c610e8b6e04bd81edab77d4b7ec3dd074edd88** (recorded as merge parents) and `k301/relay` **2d079decff01d0c8a2afef32e6dacdd9de599a77** (stages 06c171f, 7f39948, 7fba9da, 2d079de). The latter was selectively imported: its annotated populated JPEG is private and **not** in delivery-branch history. The tar in `../k301-relay/proof` contains inspection-only project overlay text, no vendor model or image. No supplier or CAD upload, push, order, or powered operation.

### Receipts, available now

```
python3 -B review/k301-selection/verify.py
python3 -B review/k301-selection/verify.py --work .git/k301-selection
python3 -B review/k301-selection/verify.py --release   # must return nonzero
python3 -B review/harness-fuse/verify.py --private /var/tmp/tb-harness-reloc
```

`--work` binds **every private TE solved case row**, including the individual `actual_drop_mV` values, to the archived per-mesh case. `python3 -B review/k301-selection/test_trial_binding.py <private-te-dir>` independently exercises both original private rows and rejects a voltage-only mutation at unchanged branch currents, losses and residuals. This targeted binding check does not require (or weaken) the historical selection's no-hardware-change guard. `--work` verifies **this run** including actual plotted films, STEP-bound pixel files, whole-board solved branch rows, camera pairing, two meshes and both directions of COM. Actual private files on this host: `.git/k301-selection/{cam,bom,power,te,area,views}`; plate `views/comparison.jpg`. Original active all-fitted assembly/caches at `/var/tmp/tb-harness-reloc/model`, original rejected native/assembly at `/var/tmp/k301-relay-qfinal`. Do not distribute these directories. Selected [native pipeline and 12 views](../harness-fuse/REPLAY.md), [rights and model limitations](../render-assets/README.md); [trial reproduction incl five OEM pin tips](../k301-relay/REPLAY.md). The deliverable can be reviewed without restricted CAD, but private pixels cannot be recreated without having the correctly licensed, hash-matched models locally.

### Fresh rerun (local, isolating workspace)

Use KiCad 10.0.8 Python/CLI and the already installed, hash-matched library/cache. No `--fetch`. Never run Python with `-O`. Start at repo root. Disk use and runtimes depend on available CAD kernels; keep private work out of tracked paths. Explicit absolute paths below apply only to this workstation, not to part sourcing.

```bash
set -eu -o pipefail; umask 077
W=$(mktemp -d "$PWD/.git/k301-repeat-XXXXXX"); export TMPDIR="$W" PYTHONDONTWRITEBYTECODE=1
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TB_KI
export FEM_PYTHON=$HOME/.cache/tidyboard-finish95-fteLjc/relief/.git/closure/fem-venv/bin/python
export CAD_SITE=$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages
export CAM_SITE=$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages
export PYTHONPATH="${PYTHONPATH:-}:$CAD_SITE:$CAM_SITE:$PWD/hardware/tidyboard/tools"
B=$PWD/hardware/size25-six/tidyboard.kicad_pcb; Q=/var/tmp/k301-relay-qfinal; D=review/k301-selection
bash manufacturing/size25/gate.sh "$B" "$W/cam"
python3 -B review/k301-research/net_gate.py --control --board "$B" --proof "$W/cam" --films "$W/cam/films" --out "$W/lands.json"
SCRATCH_DISK="$W" bash review/k301-research/check.sh     # includes wrong-island, swapped throw and release negatives
python3 -B manufacturing/final/reconcile.py --board "$B" --sch "${B%.*}.kicad_sch" --selections review/harness-fuse/bom/selections.csv --out "$W/bom"
cmp "$W/bom/bom-per-ref.csv" review/harness-fuse/bom/bom-per-ref.csv
FEM_BARREL_MM=.018 bash manufacturing/size25/power.sh "$B" "$W/cam/gate.json" "$W/power"
bash "$D/trial_power.sh" "$Q" "$W/te"   # inspects trial pins, saved/refill, original films and STEP before solve
for mesh in .30 .15; do
  env -u PYTHONPATH -u LD_LIBRARY_PATH OPENBLAS_NUM_THREADS=1 FEM_BARREL_MM=.018 FEM_SNAP_MM=.0001 "$FEM_PYTHON" -B "$D/trial_power.py" solve "$W/power/joined_power.json.gz" "$W/paired-control-$mesh.json" "$mesh"
done
python3 -B "$D/contact_budget.py" > "$W/contact-cases.json"; cmp "$W/contact-cases.json" "$D/proof/contact-cases.json"
python3 -B "$D/area_compare.py" "$Q/trial/hardware/size25-six/tidyboard.kicad_pcb" > "$W/budget.json"
python3 -B "$D/free_delta.py" "$W/cam" "$Q" > "$W/free-delta.json"
python3 -B review/space-budget/area.py --out "$W/area"
python3 -B review/space-budget/draw.py "$W/area/map.json" "$W/section-map.png"
python3 -B "$D/views.py" "$W/views"
```

The joined comparison uses the *control's source/sink currents* on the trial's actual exported foils. Only `K301.11/.12/.14` becomes `.4/.3/.5`. No invented source rail, changed branch loads, forged board hash or released-population whitelist. On the original copper the comparison solver reproduced **the entire native joined-power `case` object exactly on both meshes** (including per-net drops, powers and residuals). Inspect `proof/{selected-power,trial-power}.json` and `proof/trial-joined*.json.gz`. Host solve independently uses the unchanged shared-return kernel on both native files. Finite-element sheet/barrel loss at fixed copper temperature is not device temperature or safe current. Comparing the full-system trial is an additional rejection check; it is not permission to manufacture.

**Interpret the PTH electrode model correctly:** exported pad flashes are sampled at their centres. The sheet FEM joins centre electrodes with a barrel-shell conductance; it does not excise a drilled annulus and distribute current over each wall/lead, or credit solder fill. Mesh refinement does not eliminate this systematic difference (e.g. two Ø1.30 mm vs one Ø2.15 mm terminal). Local mV differences are centre-electrode estimates, not a physical margin until an annular-wall sensitivity or four-wire hot/aged fixture check substantiates them. This is distinct from CAM continuity, which subtracts the actual drills and joins plated walls geometrically.

The rerender verifies both full native assemblies against their recorded exports, opens all 247 mounted occurrence models, checks the actual BOM populations, board, model hashes and camera arguments, then makes six separate KiCad renders from installed overlays. Renderer noise and timestamps/absolute model paths can change hashes across fresh runs; compare native/film identity, registered geometry, parts, camera and numeric results. Do not use another run's image/film digest as its receipt. Gerbonara warns about KiCad's Excellon G90 header placement; physical hit/slot registration, plating and island checks still ran. The local CLI substituted Noto Sans for missing Nasalization Regular in rendered graphics. No cosmetic warning or clean DRC certifies any release hold.

# Inspect without replacing the active project

The exact nonpromoted run is on this host at `/var/tmp/k301-relay-qfinal/`. `trial/hardware/size25-six/tidyboard.kicad_pro` there opens directly with editable PCB and sheets, local relay library and real model. Use only a disposable copy for interactive review. `films/`, `pins.xml`, `assembled.kicad_pcb`, `native-all.step`, `native.png`, `TE-source/` and `TE_1393280-6.step` there belong to this trial only. Never substitute these for active manufacturing outputs. Published content hashes and metrics are in `proof/`. The catalog model is local for engineering review; no supplier/publisher upload, product order, board operation or claim to redistribute original CAD.

From the unchanged 6556828-based active design, materialize the **exact** checked board in a new directory (not in `hardware/`):

```sh
D=$PWD/review/k301-relay
W=$(mktemp -d /var/tmp/k301-inspect-XXXXXX)
cp -a hardware "$W/hardware"
tar xzf "$D/proof/inspection-native-overlay.tgz" -C "$W/hardware/size25-six"
cp /var/tmp/k301-relay-qfinal/TE_1393280-6.step "$W/hardware/size25-six/mechanical/"
sha256sum "$W/hardware/size25-six/tidyboard.kicad_pcb"
# 53d6a03e4efee7a93f5da9067c3271925eff8fcc24d1da25c8d7d4e25617035d
```

`trial.py WORKDIR proof/routing.json` is the recipe variant: pass a fresh path and `TE_MODEL=/path/to/TE_1393280-6.step`; it builds another registered native trial (new KiCad IDs on new tracks etc., not byte-identical). Omit record for the exploratory constrained placement/router search. Per-run hash locks must not be reused for newly generated boards. Planner was a geometry search, not a proof of optimality or an electrical qualification. Old fuse area was not double counted; prior native artwork is not modified.

Primary model recovery: **TE exact product 1393280-6 → CAD Files → 3D PDF → `ENG_CVM_1393280-6_B1.pdf`**, SHA-256 `2530c503595229f98762be79a877bf7c518c721b13aa4b7f41a0ab6b50c12043`. In this matching PDF object 8 is a FlateDecode U3D stream (20800 compressed bytes), yielding 36556 bytes SHA-256 `1bbee726ff5c0efb154d0a004e86223502efc9e865a159d467639c66d95f5424`. Decode public OEM mesh locally with [u3d-to-stl](https://github.com/mradugin/u3d-to-stl), source archive SHA-256 `19108e318f5ace94502cd397c2057b98dbfc405cb2e4ceb7f1ce1d61880f437f`. Single CLOD continuation `C-1393280-6`, 1391 faces, 1717 positions. `python model.py relay_C-1393280-6.stl OUTPUT.step` with OCP sews exactly these facets and transforms `(x,y,z)→(−x+0.10,−y+0.04,z+9.90)` mm; checks all five tip centres, fixed bounds. One valid closed 1427.952 mm³ solid, 0 free edges, no corner/box substitute. STEP file creation stamps vary. An unverified lookalike CAD part must not replace it.

To recheck the persisted electrical/mechanical data (no KiCad DRC exclusions added):

```sh
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export PYTHONDONTWRITEBYTECODE=1
D=$PWD/review/k301-relay; Q=/var/tmp/k301-relay-qfinal
python3 "$D/check.py" "$Q"
python3 "$D/check.py" "$Q" --release  # must return nonzero: intentionally held
```

The lineage of inspections:

* `pins.py` transforms only the five old K301 identities of the **independent** `6556828` harness-population contract. `kicad-cli sch export netlist --format kicadxml`, `pcb drc --severity-all --schematic-parity` (saved and `--refill-zones`), `sch erc --severity-all`, native connectivity across **individual** pad UUIDs. `selections.py` updates only the review BOM. `manufacturing/final/reconcile.py --board ... --sch ... --selections ... --out ...` reconciles aliases, native landed components and no-place assignments.
* `kicad-cli pcb export gerbers --check-zones -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,Edge.Cuts,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste` and `pcb export drill --excellon-separate-th`. `manufacturing/size25/{register,cam_audit,process_cam}.py`, `hardware/tidyboard/tools/process_holes.py`, `review/exact95/process_screen.py` on **new** native board/films. See the environment in `../harness-fuse/REPLAY.md`. `check.py` checks film hashes, registration and electrical partitions independent of candidate pad count. No global `population.py` whitelist was changed.
* `overlay.py` transfers the locked 6556828 **model-only** registrations to the new native project, replacing K301 only; KiCad native STEP `--no-board-body` and 3D render, then `assembly.py` with the same CAD environment as the baseline. Board pose and actual CAD boxes included, not a static before/after image. `area.py` measures site and pockets. `hot.py export/solve` with frozen host FEM environments and `FEM_SNAP_MM=.0001 FEM_BARREL_MM=.018 OPENBLAS_NUM_THREADS=1` computes local comparative hot terminal resistances at **9/11 A**. These are three-terminal-leg DC screens only; cannot supersede system SI, regulator, pack, thermal and mechanical qualification.

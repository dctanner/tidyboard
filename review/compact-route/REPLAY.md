# Local replay and evidence scope

The native projects are the authoritative deliverables, not coordinate overlays. Use `tidyboard.kicad_pro` in the exact candidate directory. Marking a project present is not promotion. Keep this entire work on review branches. Disk-backed scratch, KiCad **10.0.8**; no network or live hardware. `native/` contains scalar engineering receipts, not fabrication authorizations. All copyrighted native fitted STEP assemblies stay under `/var/tmp/compact-first-layout/model-*` on this workstation. Third-party source shape files are not redistributed.

At repo root:

```sh
python3 review/compact-route/attest.py
sha256sum -c review/compact-route/evidence.sha256
B=$PWD/hardware/compact-first-bay/tidyboard.kicad_pcb
W=$(mktemp -d /var/tmp/compact-recheck-XXXXXX); umask 077
bash review/compact-route/check.sh "$B" "$W/cam"
# For the smaller cut, set B=.../hardware/compact-first-bay-increment/tidyboard.kicad_pcb; use NEW scratch.
```

`check.sh` uses the exact `fc8a07c5` baseline only to derive the independently frozen expected 1054 pin identities. It does NOT retag the target PCB. Both fresh DRC passes, complete XML, copper and through/NPTH tools/slots come from the actual new project. `register_native.py` retains original plot tolerances and one-to-one matching, corrects a lexicographic endpoint reversal when a previously vertical arc ends differ slightly in Gerber, and *additionally* checks arc midpoints. Assertion JSON distinguishes process/fit issues from connectivity. Read `features_issues`, `process_mismatches`, `fit_objections`; all three are empty for both published `bay` finalists. The `wide` intermediate is separately classified, not an alternate passing plot set.

```sh
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export OPENBLAS_NUM_THREADS=1 FEM_SNAP_MM=.0001 FEM_BARREL_MM=.018
export PYTHONPATH="$PYTHONPATH:$PWD/hardware/tidyboard/tools:$PWD/manufacturing/size25:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages"
FEM=$HOME/.cache/tidyboard-finish95-fteLjc/relief/.git/closure/fem-venv/bin/python
python3 review/compact-route/hot.py export "$B" "$W/pack.gz"
for A in .30 .15; do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" review/compact-route/hot.py solve "$W/pack.gz" "$W/pack-$A.json" "$A"; done
python3 manufacturing/size25/power/shared_ground.py export "$B" "$W/host.gz"
for A in .15 .075; do env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" manufacturing/size25/power/shared_ground.py solve "$W/host.gz" "$W/host-$A.json" "$A"; done
env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM" review/compact-route/mobile.py "$W/host.gz" "$W/mobile.json"
python3 review/compact-route/heat.py "$B" "$W/cam/films" > "$W/windows.json"
python3 manufacturing/size25/six/surfaces.py "$W/cam/films" "$B" > "$W/reference.json"
python3 manufacturing/final/reconcile.py --board "$B" --sch "${B%.*}.kicad_sch" --selections review/harness-fuse/bom/selections.csv --out "$W/bom"
cmp "$W/bom/bom-per-ref.csv" review/harness-fuse/bom/bom-per-ref.csv
```

Model-only overlay (all 247 actual placements), model lock and private available asset set are required. The locked incumbent overlay is only an asset source: model clauses are imported by ref and normalized local-pad signature; all non-model native text must remain identical to the actual target. No inherited body pose or 2D mark is used as 3D proof.

```sh
M=$W/model; CAD=$HOME/.local/share/uv/tools/print-check-toolkit/bin/python
python3 review/compact-route/mounted.py "$B" "$M" /var/tmp/tb-harness-reloc/model
bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb export step --no-board-body -o "$M/native-all.step" "$M/assembled.kicad_pcb"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" review/compact-route/solids.py "$M"
python3 review/compact-route/install.py "$B" "$M" "$W/cam" > "$W/installed.json"
python3 manufacturing/size25/six/shoes.py "$B" "$W/cam/fit.json" > "$W/shoes.json"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" review/compact-route/lips.py "$M" "$W/shoes.json" "$M/backup.step" > "$W/lips.json"
```

`route.py`/`coupled.py` implement the constrained native moves, optionally capped by a frozen-core reverse-travel graph or solved together on two axes. The G2RL, converter, shunt, guard and J201 use actual pad and track obstacles, not new footprints with ideal leads. `bay.py` searches true bottom courtyards and routes the passive coil and adapter branch on a four-routing-layer grid (In1 and In4 are not signal jumpers). `legends.py`, `grid.py`, `bay_finish.py`, `postvia.py`, `land.py` and `reinforce.py` are individual finishing steps, not a black-box production autorouter. Keep the stock six-layer project rules. Final zone refill must use `kicad-cli pcb drc --refill-zones --save-board` with the matching project before film export. A Python-only placement refill passed native DRC in one trial but did not register all foil areas; the fresh official refill fixed it. CAM feedback moved a stitch at H2 to meet the stronger 0.45-mm drill-wall screen. Templates `compact-moves.json`/`bay-route.json` describe the mid-search movements/centerlines, not the final source hash or nominal die tolerances; the final proof in this directory controls. Generator results may vary with solver/library versions; always recheck exact final bytes. Do not run the search against the incumbent in place.

`gather.py /var/tmp/compact-first-layout /var/tmp/tb-harness-reloc` collects bound receipts for this run. `area.py` projects locked fitted boxes through native poses and unions native courtyards. `map.py` draws the installed target STEP body boxes; use signed-axis/height checks in `*-proof` for 3D verification. Actual component STEP outside the repo, coupon/test instrument data, cable aging, enclosure mechanics and an energized robot qualification are separate gates.

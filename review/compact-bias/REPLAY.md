# Reproduce the engineering selection offline

Use the repo root. This is **not** an upload/release script. The active project is `hardware/compact-bias/tidyboard.kicad_pro` (not `hardware/compact-first-bay`, which here still contains the original unassisted bay). The selected PCB, all schematic sheets and parts are bound by [`evidence/private-index.json`](evidence/private-index.json). Old directories and historical READMEs describing a different active project do not supply assembly data for this revision.

```bash
sha256sum --quiet -c review/compact-bias/inputs.sha256
python3 -B review/compact-bias/verify.py
python3 -B review/compact-bias/audit-decision.py
python3 -B review/compact-bias/test_gate.py
# Workstation/private-input checks, incl. exact local database and source datasheets:
sha256sum --quiet -c review/compact-bias/private-prereqs.sha256
python3 -B review/compact-bias/verify.py --private /var/tmp/hybrid-selection-dz12OC/promoted 1
# Must fail, never release:
! python3 -B review/compact-bias/verify.py --release
# Fresh committed sources; supply a NEW disk directory outside the checkout:
bash review/compact-bias/replay.sh /var/tmp/compact-bias-another-unpowered-inspection
```

**What is recomputed:** an isolated committed source export, saved/refill KiCad 10.0.8 all-severity DRC + schematic parity, ERC, full XML; isolated candidate-only 13 Gerbers + job, separate PTH/NPTH, native-vs-artwork registration, independent pin graph and hole/cap/stencil checks. Candidate `cam1/films/` contains **only** its 16 inspection artifacts. The reference-only six-foil plot used for the SI delta is separate. Same-board native FEM at two densities each for feed and ports; signed returns, all four CC orientations and independent divider/feedback extremes. Per-ref BOM, model overlay, actual re-exported STEP, OCC back-read/pair comparisons and selected private native renders. Poses/individual numbered package witnesses, independent nine-land X2 orientation check, supplementary real plug/backup-shoe/optional cooler screens, local heat and offline parts snapshot. Finally `index.py` binds regenerated outputs, and `verify.py --evidence <work>/evidence --private <work> 1` cross-checks private objects. No user project edit or committed evidence rewrite in replay. Generated STEP and Gerber timestamps/asset paths can change; compare **physical partitions, dimensions, scalars, poses and source digests**; do not force old image/file hashes on new exports.

**Private paths for this inspection:** `/var/tmp/hybrid-selection-dz12OC/promoted/cam1/{saved.json,refill.json,erc.json,pins.xml,films/}`, `/var/tmp/hybrid-selection-dz12OC/promoted/fit1/{assembled.kicad_pcb,native-all.step,top.png,bottom.png,angled.png,inspection.jpg}`. Each path exists in this local run; content digests in [index](evidence/private-index.json). At nominal KiCad requested 1280×960 the delivered build wrote 1264×928 pixels. These are private workstation paths, not portable URLs or a permanent asset store. A licensed user can regenerate in a different private scratch path. No vendor images/STEP or build bundle redistributed.

**Workstation prerequisites, no online fallback:** `~/.local/share/seeed-kicad-mcp/env.sh`, KiCad 10.0.8 CLI/bindings, gerbonara/shapely/CAM dependencies, FEM numpy/scipy/triangle (`FEM_PYTHON` override), CAD build123d/OCP (`CAD_PYTHON` override), PIL, `bwrap`, installed KiCad model libraries. See `env.sh`. The hash-locked `/var/tmp/compact-first-layout/model-bay-plus/assembled.kicad_pcb` plus its per-occurrence solid-fit bounds and existing private component STEP library establish the unchanged normalized poses/assets. They are **inputs**, not substitutes for exporting the changed fitted article. `orient.py` validates the inherited pad signatures/assets; new parts use this project’s own footprint and chosen asset. Also needed: `/var/tmp/fit-close/cm5bounds.json`, checked local official Argo sink STEP (or `ARGO_SINK`), the installed USB plug fixture, and `/var/tmp/parts-close/db/parts-fts5.db` (offline 4 Dec snapshot). See [reference asset/overlay reconstruction](../compact-route/REPLAY.md). Dated stock/price is not a promise. Missing Nasalization font uses Noto Sans; Excellon G90 header warnings and KiCad duplicate-image-handler debug diagnostics are not silently reclassified ERC or DRC findings.

**Independent clean repeat:** [receipt](evidence/repeat.json). `/var/tmp/hybrid-selection-dz12OC/clean3` was regenerated from a clean committed source export, with separate CAM, all-fitted STEP, images, plug/cooler and electrical solves. Final collector re-read both private raw runs after correcting the public source-range summary from one idle row to all rows. The 325-partition method recovered the same 1,075 pin identities; all reported loaded minima and pack-loss sums matched in these two runs (not an accuracy guarantee). `python3 -B review/compact-bias/repeat.py /var/tmp/hybrid-selection-dz12OC/clean3` checks the registered private objects, net partitions, geometry, source range and numerical deltas without demanding equal timestamp/absolute-path hashes. The prior development replay was rejected for an incomplete shared input export and then a requested-vs-written renderer size check; neither was a hardware pass or a change to the PCB.

## Six-board comparison provenance

The four controls were loaded from separate native directories in this tree, not modeled by changing the length/width of one board. The sibling **whole projects** were independently checked out/read, re-plotted, re-solved and re-fitted from their actual commits. Their own replay procedures are in `072d238:review/compact-hybrid/REPLAY.md` and `ffaa80d:review/compact-hybrid-bare/REPLAY.md`. Private outputs here: `/var/tmp/hybrid-selection-dz12OC/{h,b}`. The original sibling verification and the subsequent common engineering reanalysis are distinct: passing an earlier program using the reference-only boost corner does not pass the adverse comparison. [Raw/independent-replay pointers](evidence/comparison-inputs.json), [corrected scores](evidence/common-results.json). Public `comparison-rows/` files contain raw numerical inputs, **not** release voltages. In particular `compare.py` replaces legacy nominal-reference additions in the A22 rows; don't read those fields as a result for the actual component tolerances.

To regenerate the comparison after the selected replay, use a new `ROOT` outside any checkout. `ROOT/promoted` must be the new selected replay result (it is also suitable as `replay.sh` output). The A22 project lives in its own detached checkout, not in the active project.

```bash
D=review/compact-bias
ROOT=$(mktemp -d /var/tmp/compact-bias-six.XXXXXX); chmod 700 "$ROOT"
git worktree add --detach "$ROOT/h-source" 072d2381faa894054e48be8732eade45b011d039
bash "$D/replay.sh" "$ROOT/promoted"
for id in base bay inc power hybrid; do
  bash "$D/comparison-run.sh" "$id" "$ROOT/common/$id" "$ROOT/h-source"
done
(export W="$ROOT"; source "$D/env.sh"; python3 -B "$D/compare.py" "$ROOT" "$ROOT/h-source" >"$ROOT/common-results.json")
```

Comparative source terms: baseline, unassisted bay, increment and selected use physical OKR outputs conditioned at 4.960/5.230 V, not a guaranteed Murata trim range. Remote A22 boards use separate local and pickup nodes, fitted 13.7/13.8 kΩ & 1.5 kΩ ±.05% and 78.7/10 kΩ ±.1%, opposing 25 ppm/K ×100 K, 495–505 mV main ref, 591–609 mV boost ref **and** §5.6 adverse −4.2%, 100 nA operating FB qualification cap / 95 µA GOSNS / 30 nA boost FB, .10 Ω link/lead allowance, worst summed actual feedback geometry incl. shared lower-sense gain, and ±11/25 mV budget. Actual defaults, grounds and additional divider current included or conservatively bounded. The selected precision bias uses the **fitted** 10 and 5 ppm/K, not matched/common TCR. On all six two simultaneous 1.50 A VBUS sources, .250 A east plus .200/.211/.250 A west, 2.95 A CM5, 8.50 A main allocation, 80 °C/90%/18 µm, common return loads, three modes × four flips. The independent controls’ topology/orientation/asset provenance and formation of the exact article are historical; product, process, stock, device thermal and physical qualification remain open.

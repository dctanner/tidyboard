# Reproduce or refuse the integrated article

From the root of the local `lowz/fix` comparison branch (`lowz/select` at `c9238ab` remains unchanged), KiCad **10.0.8**, installed native model/footprint libraries, Seeed local MCP, local gerbonara/shapely, OCP/build123d, system PIL and FEM dependencies in `review/compact-bias/env.sh`. The companion branches are *local inputs*: FET donor `3eacc201d0e1be475ca59e1703d13f67c802a2f9`, cap donor `f08f31b6ccf7a49656cacc2894d79352e46941cb`, base `cc078f3`. Their tested histories are parents of `705f880`; a plain checkout of the integrated revision does **not** require the mixed capacitor-only native or FET-only board as its active assembly. Retrieve donor studies without switching projects: `git show 3eacc20:review/lowz-fets/README.md`, `git show f08f31b:review/lowz-caps/README.md`. The BOM's historical “see lowz-caps README” refers to the latter, not a second active board. The intermediate dry-polymer bank is **not** selected.

Fast offline checks (no new CAD results asserted by hash verification):

```bash
python3 -B review/lowz-select/verify.py
python3 -B review/lowz-select/verify.py --private "$PWD/.git/lowz-final"
! python3 -B review/lowz-select/verify.py --release
! python3 -B review/lowz-select/verify.py --board hardware/compact-bias/tidyboard.kicad_pcb
```

`--board` on the actual cap-only or FET-only source **must refuse** even if its own lane checks were green. Optional `--private` binds the inspected overlay, assembly STEP, check films, profile and angled PNGs to the *original* inspection index. New outputs have different timestamps and absolute paths; use new collector output for them, never edit hashes to make a replay pass. Do not run Python with `-O` (validation assertions).

Fresh scratch **inside this checkout’s private `.git/`**, never in a tracked directory. Read-only licensed inputs: `/var/tmp/hybrid-selection-dz12OC/promoted/fit1` registered `compact-bias` assembly, its original absolute model paths resolving locally including official CM5R5 geometry, `/var/tmp/fit-close/cm5bounds.json`, Argo CM5 sink, local catalog and compiler installations. Official source SHA `6adc64e5f69b2799b65d56c94b3543bad136fa4191cadaba0aa0e49fa345598f`; display variant `568a8b72d13dbda830b550e8f5bc16cbb9a78e659d8f761360bb6075290d2678`, one soldermask colour only. The fallback is not a geometry proxy for the new board. Missing private assets **block** the assembly proof, not permission to silently use an envelope. For original acquisition/provenance see [earlier replay](../compact-bias/REPLAY.md); this workflow does not fetch anything online.

```bash
set -eu
# Use a disk-backed temporary directory for KiCad, OCP, shell and Python children.
mkdir -p "$PWD/.git/lowz-disk-tmp"; export TMPDIR="$PWD/.git/lowz-disk-tmp"
umask 077; export W=$(mktemp -d "$PWD/.git/integrated-recheck.XXXXXX")
D=review/lowz-select; P=/var/tmp/hybrid-selection-dz12OC/promoted/fit1
# Exact donor integration; restore original C911; then deterministic native can and transfer routes:
bash "$D/rebuild.sh" "$W/rebuild"
# Real saved/refilled DRC + parity, XML+ERC, X2 films and Excellons, independent unions, process + access:
bash "$D/verify-cam.sh" "$W/cam2"
# Two densities each, full-board hot contacts, pack/charge and localized thermal sensitivity:
bash "$D/solve.sh" "$W"; bash "$D/thermal.sh" "$W"
# Export the merged source as a private assembled STEP, OCC backread and all-pair check:
bash "$D/verify-fit.sh" "$P" "$W/fit2"
bash "$D/post.sh" "$W"        # BOM/CPL/land/marker, SI, process, actual plugs, split lips & sink
bash "$D/views.sh" "$W" "$P"  # new native obliques + two STEP silhouettes in identical XZ camera
source review/compact-bias/env.sh
# Required second isolated compile; compare geometry, not timestamp-sensitive header bytes.
bash "$D/verify-cam.sh" "$W/repeatcam3"
python3 "$D/repeat.py" "$W/cam2" "$W/repeatcam3" > "$W/repeat.json"  # archived as repeat.json beside this document; --private reruns this comparison
for run in cam2 repeatcam3; do python3 "$D/can-films.py" "$W/$run" "$W/$run-proof"; python3 "$D/fr-films.py" "$W/$run" "$W/$run-proof"; done
python3 -B "$D/policy-provenance.py" "$W"
python3 -B "$D/repair-check.py" "$W"
python3 "$D/collect.py" "$W" "$W/evidence"
```

To reproduce the adverse controls, supply private `cam2` scratch from the `03f69d61` PCB at `c9238ab` or `49e780ca` PCB at `afcb506`, compiled with its own full project, to `can-films.py <that-cam2> <fresh-output> --control`. The check must observe leakage-pattern violations; no promotion of donor/control data. The `--control` option is never an exemption in `repair-check.py`.

New STEP solid runtime can take minutes; wait for the scripts to exit successfully **before** post/collector, not just for an empty output file to appear. `post.sh` needs the regenerated hot `.12` rows. `verify-cam.sh` demands a fresh scratch, checks warning signatures against the base; fixed project has only baseline DRC ignore policy. Electrical graph: `compact-bias/expected.py` uses original independent oracle + pinned existing bias changes, then checks six specified new capacitor pins and original Q G/D/S alias nets. `cam_audit.py` constructs per-film geometric metal components, drills/slots and plated bridges across actual layers before checking attributed pin memberships, not visual dot counting. No process mismatches may be waived. `verify-fit.sh` imports the 257-occurrence assembly, registers unchanged exact bodies to parent and new bodies to actual poses/face; `orient.py` checks all 284 footprint records beyond just model lists. `land.py` separately checks the handed p9 TI G/D/S copper/paste in signed X2. The RYHT generator is historical only (archive `0c9b57c`); the installed default uses original FR. Inspect installed Q5B lands/solids; do not simply replace STEP models in a different PCB.

**Observed private run** `.git/lowz-final/{cam2,repeatcam3,fit2,bom}`. `.git/lowz-fixed/` is a **failing FR control** (run `fr-films.py .git/lowz-fixed/cam2 <fresh-control> --control`), not the final article. `.git/lowz-fr/` and `.git/lowz-fix/` (no `ed`) are prior/adverse studies, **not** the final run; `.git/lowz/` belongs to the Honor study; fresh rendered profile-before/after and top/bottom angles under `fit2`. [Repeat receipt](repeat.json): two full physical partitions and all reported geometry match, not a concatenation of the donor passes. Early interrupted scratch directories and an incomplete `repeatcam` script invocation do not form evidence. Diagnostic font fallback, duplicate image-handler messages and Excellon G90 notices are distinct from DRC/ERC. [Index](evidence/index.json) binds every fitted item, public scalar receipts and private CAM/render hashes. No private vendor solids, inspection films, images, temporary lockfiles, external service calls or production instructions in the new Git files.

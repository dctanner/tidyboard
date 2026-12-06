# Reopen/replay on disk (unpowered)

Use `hardware/mobileclose-verify/tidyboard.kicad_pro` in **KiCad 10.0.8** with this repository's relative libraries. Native `73195b45…b25aef`. Do not send files to an order or CAD service. `evidence/INSPECTION-ONLY-CAM.tgz` contains the exact Gerbers, job and separate drills plotted from this native, not a release package. `evidence/receipt.json` binds project, code and binary hashes; no deployable image, EEPROM or hardware commands shipped. Keep `.git` disk-backed; no tmpfs solves. For a source archive without `.git`, create an empty local `.git` scratch directory before `audit.py`, or run in a local clone.

```
python3 -B review/mobileclose-verify/audit.py
python3 -B review/mobileclose-verify/audit.py --release     # must REFUSE, exit 3
bash review/mobileclose-verify/check.sh "$PWD/.git/new-cam"
bash review/mobileclose-verify/power.sh "$PWD/.git/new-power"
python3 -B review/mobileclose-verify/model.py "$PWD/.git/new-power"
# cc, ngspice, avr-gcc w/ avr-libc; optional libsimavr-dev exposes SIMAVR_USR
bash review/mobileclose-verify/test.sh "$PWD/.git/new-fw"
```

`check.sh` uses the toolchain environment named in the source (KiCad 10 pcbnew + footprint libraries, PIL/numpy/gerbonara/shapely/cam_audit). XML oracle starts at the pragmatic native then adds *both* explicit circuit ECO pin contracts. Film witness uses X2 geometry incl separate JST mechanical tabs even though their pad numbers match. `power.sh`: set `FEM` to the offline Python with scipy, numpy, triangle and shapely used by `manufacturing/size25/power`. Two ports meshes, 2 path meshes and a four-orientation/dynamic run can take several minutes. `model.py` consumes only the newly extracted board-specific transfer nets and those results; it does not copy the donor's power limits. `plant.py` integrates continuous waveform slopes and exposes fault counterexamples. `analog.py` runs ngspice on fitted threshold and gate components. Code should meet deadlines on the *actual* target; `fw/cycle_fixture.c` never drives hardware, uses instruction-level execution with simulated transaction durations. For this run: avr-gcc 14.3.0, libsimavr 1.6 from locally extracted Ubuntu packages; `SIMAVR_USR=$PWD/.git/joint/simulator/root/usr` or compatible installation. Embedded code source is `fw/main.c`, **not** `cycle_fixture.c` or the host simulator. Do not program any target.

From KiCad 10 Python, `registered.py path/to/register.json` regenerates distributable face drawings; `public_views.py NEW_DISK_DIR` regenerates registered oblique mask/copper pictures with only three illustrated shunt envelopes. `views.py NEW_DISK_DIR` requires private fitted asset snapshot `/var/tmp/tb-harness-reloc/model/assembled.kicad_pcb` (hash checked), verified CM5 R5/package solids+system plugin sandbox; records private images in the scratch folder and `views/manifest.json` binds the images. `audit.py --private-images "$PWD/.git/joint/view3"` checks all five locally. Source assets/vendor-derived rendered pixels are not redistributed. Footprint body bounds, images and quiet plots do not validate fit under load.

## Construction, not a paper merge

Both sibling parents are preserved in Git: modes `11b56440768059c3c060ec8410f81a866c748adc`, monitor `b1e666733c4b3499bfc098ce0855bd12acdd5962`. Donor started from `hardware/pragmatic-fit` at `59e93e50…`. To replay the ECO in **a disposable disk clone** with the KiCad 10 environment sourced:

```
W="$PWD/.git/replay"; mkdir -p "$W"
git archive b1e6667 hardware/mobileclose-monitor | tar -xC "$W"
git archive 11b5644 review/mobileclose-modes hardware/guard/tools | tar -xC "$W"
python3 -B "$W/review/mobileclose-modes/apply.py" "$W/hardware/mobileclose-monitor" hardware/replay-verify
python3 -B review/mobileclose-verify/finish.py hardware/replay-verify
python3 -B review/mobileclose-verify/materials.py hardware/replay-verify
kicad-cli pcb drc --refill-zones --schematic-parity --severity-all --exit-code-violations hardware/replay-verify/tidyboard.kicad_pcb -o "$W/refill.rpt"
```

The first step alone leaves **two open inter-lane buses**. `joins.json` is the routed controller↔ADC ledger, mm, foil 0..5 F/In1/In2/In3/In4/B; two coordinates denote a plated through via, five a foil plus track endpoints. `finish.py` replays the checked seam, changes real source-side and motor shunt variants and pack early R in capture/BOM/native, refills and saves. `seam_design.py` and `seam_copper.py` are pinned parent construction inputs for the pin oracle and final ledger; their original values are not released procurement data. Native regenerated UUIDs need not be byte-identical; check geometry, electrical partitions and your own hash-bound receipts. The tracked full native, receipt and film hashes—not a fresh auto-router or a screenshot—identify the reviewed article.

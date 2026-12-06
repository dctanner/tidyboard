# Offline inspection replay

Use KiCad 10, pcbnew, ngspice, the project’s Python packages per [base replay](../mobile7-integration/REPLAY.md), and fresh disk scratch with sufficient space (not tmpfs). No checkout/reset over untracked CAD. No RFQ, upload or hardware. The captured native is authoritative; KiCad regenerates object UUIDs and Gerber dates. A future board needs new evidence.

From this private `pragmatic/fit` clone:

```bash
D=review/pragmatic-fit; W=$(mktemp -d "$PWD/.git/recheck.XXXXXXXX"); export TMPDIR=$W PYTHONDONTWRITEBYTECODE=1
python3 -B "$D/audit.py"
# --release must exit nonzero; do not script around the engineering refusal.
python3 -B -m unittest discover -v -s "$D"  # 4 combined + 4 analog + 6 reference-policy tests
python3 -B -m unittest discover -v -s hardware/size25-six/load_profile  # 15 baseline regressions, not physical qualification
gcc -std=c11 -Wall -Wextra -Werror hardware/mobile7-local/firmware/test.c -o "$W/local-reference" && "$W/local-reference"
python3 -B review/mobile7-integration/local/verify.py  # 949bfbd0 negative control
python3 -B "$D/transient.py" "$W/spice"
bash "$D/check.sh" "$W/cam"       # fresh native CAM/DRC/ERC and independent film union
bash "$D/power.sh" "$W/fem"       # native export, two meshes, output/contact matrices, 1024 dynamics
python3 -B "$D/budget.py" "$W/fem" > "$W/joint-budget.json"
```

`check.sh`/`power.sh` set the bundled CAD environment and isolate FEM interpreter. Set `FEM` to a venv with shapely>=2, scipy, numpy & triangle if the local cached venv moved. Fresh CAM dir contains six registered conductor films, mask/paste/silk, profile, PTH/NPTH and job file. Archived inspection bundle checked against all native-registration file SHA-256s by `audit.py`; not shop data. The pre-buck selected baseline registration used the same `kicad-cli pcb export gerbers`/`drill` and `manufacturing/size25/register.py` on the unchanged `hardware/size25-six` in separate disk scratch. Code and evidence under `hardware/mobile7-local` never ran on this PCB.

Optional geometry/illustrations: source `$HOME/.local/share/seeed-kicad-mcp/env.sh` and add the CAD/Shapely/gerbonara package dirs from `check.sh` to `PYTHONPATH`. `assembly.py /var/tmp/fit-close/cm5bounds.json` checks the 1076 local official-model solid bounds, all legacy poses and real added courtyards, calculates cost from the actual population. `thermal.py "$W/fem/host.gz" "$W/thermal.json"` measures local native-copper coverage. `views.py "$W/render"` re-poses the local registered fitted assets, including CM5R5. It writes four review images and model manifest in this review folder; rerender only in disposable clone. These private model paths are **not redistributed**; lack of the assets prevents re-render, do not substitute stock marketing imagery. Manifest binds resulting JPEGs to the native and local overlay hashes. Revalidate on any connector, outline, stack or population change.

Engineering stages: `0695ba3` joined physical control/bus on full carrier; retained only actual native and relevant libraries, adding model envelopes from the bus clone. `host.py ../control/hardware/compact-control "$W/fresh-joined"` replays from the pinned control native; use the tracked mechanical assets and preserve the relative sibling library directory layout for KiCad DRC. `return_bridge.py "$W/fresh-joined/tidyboard.kicad_pcb" "$W/corrected.kicad_pcb"` applies the `cd9801b` reference repair on a **new** output. For the reported case, inspect the committed `hardware/pragmatic-fit`, not one of the generated scratch intermediates. Positive placement/DRC or passing an offline test is not an approval to populate the design.

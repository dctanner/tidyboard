# Reproduce the charger-only article (unpowered, disk scratch only)

From the root of the **isolated `lowz-repair/charge` checkout**. Preconditions identical to the [parent toolchain](../lowz-select/REPLAY.md): KiCad **10.0.8** (not the system 9), private registered parent assembly at the path below for STEP, project libraries and local Python/FEM/OCC environments. `route.py` hard-refuses the wrong input PCB or writes into the active project. To combine a different cap/electrical revision revalidate its own PCB; don't loosen the identity checks to publish this receipt for other hardware.

```bash
set -eu; umask 077
export W=$(mktemp -d "$PWD/.git/q76-replay.XXXXXX"); D=review/charge-pair; H=hardware/lowz-select
source review/compact-bias/env.sh
mkdir -p "$W/build/hardware"; cp -a "$H" "$W/build/hardware/"
B="$W/build/hardware/lowz-select"
for x in carrier battery servo outputs usb-argo guard; do ln -s "$PWD/hardware/$x" "$W/build/hardware/$x"; done
for x in tidyboard.kicad_pcb battery.kicad_sch; do git show c9238ab:"$H/$x" > "$B/$x"; done
python3 "$D/package.py" "$B/TidyJoined.pretty"; cmp "$B/TidyJoined.pretty/PowerPAK_1212_8S_GDS.kicad_mod" "$H/TidyJoined.pretty/PowerPAK_1212_8S_GDS.kicad_mod"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" "$D/model.py" "$W/recreated.step" > "$W/model.log" # original public shape; STEP header timestamps are not geometry
python3 "$D/route.py" "$B"; cmp "$B/tidyboard.kicad_pcb" "$H/tidyboard.kicad_pcb"; cmp "$B/battery.kicad_sch" "$H/battery.kicad_sch"
bash review/lowz-select/verify-cam.sh "$W/cam2"
bash review/lowz-select/verify-cam.sh "$W/repeatcam3"
python3 "$D/land.py" "$W/cam2" > "$W/land.json"
bash review/lowz-select/solve.sh "$W"; bash review/lowz-select/thermal.sh "$W"
bash "$D/fit.sh" /var/tmp/hybrid-selection-dz12OC/promoted/fit1 "$W/fit2"
python3 review/lowz-select/bom.py "$W/bom"; cmp "$H/bom-per-ref.csv" "$W/bom/bom-per-ref.csv"
python3 "$D/receipt.py" "$W" > "$W/result.json"; python3 -B "$D/check.py"
```

`receipt.py` requires both complete independently plotted sets, exact film hashes registered by two independent checks, matching partitions, all historical pin identities, clear process mismatches/issues, matching BOM/typed resistances part, native + STEP identities and hot solver results. Exact plot/STEP hashes depend on timestamps/paths. `check.py` is an offline identity/receipt check, **not** a substitute for compilation. Private acceptance took place under `.git/q76`; `.git/eval` and `.git/fsrc` are **diagnostic only**, not acceptance. No tracked Gerbers/drill/placement production package, private STEP or copyrighted PDFs.

**Search reproduction.** Local `/var/tmp/parts-close/db/parts-fts5.db` (`meta.date` Dec 4, 2026, 7,179,749 parts) is the read-only FTS5 catalog cited by the parent. Example to find the decisive 70 V entries as well as the rejected mis-tagged 60 V FETs (this is not an exhaustive worldwide survey or an electrical decision):

```bash
python3 - <<'PY'
import sqlite3,re
con=sqlite3.connect('file:/var/tmp/parts-close/db/parts-fts5.db?mode=ro',uri=True)
q='"MOSFET" AND ("@4V" OR "@3V" OR "@2.5V" OR "@3.3V" OR "@4.0V" OR "@3.0V" OR "@2V" OR "@1.8V")'
for row in con.execute('select * from parts where parts match ?', (q,)):
 desc=row[8]; vds=[float(x) for x in re.findall(r'(?:^| )([\d.]+)V(?:$| )',desc)]
 if 'n-channel' not in desc.lower() or not any(v>=60 for v in vds):continue
 for v,u,vg in re.findall(r'([\d.]+)(m?Ω)@([\d.]+)V',desc):
  if float(v)*(1000 if u=='Ω' else 1)<=120 and float(vg)<=4.17: print(row[0],row[3],row[4],v,u,vg)
PY
```

Manufacturer document numbers, URLs/hashes, drawing axes, thermal limitations and final decisions are in [README](README.md); no distributor description accepted as a bin or stock reservation. Catalog inclusion doesn't prove exact drawing, availability, warranty class or use-temperature maximum.

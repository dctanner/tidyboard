# Inspection and refusal, not a fabrication variant

Base `606f301`, selected physical board `fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a`. Mobile selection **retains** its K301 section; do not overlay the rejected G6RN onto downstream mobile revisions. The active board's current envelope itself is not enforced by K301. `proof/native.patch.gz` is a surgical git-format unified diff, applied **only in a scratch copy**. Its PCB is the tested board `26e0b237c94a510824aec4cd85d04e3454a66fe6a4d10c6ee76743cb7499fa39`. Opens directly in KiCad including custom symbol/land libraries and routed refill; no vendor STEP/pixels, orders, uploads or live activity. Editable original from this run: `/var/tmp/mobile7-relay/trial10/hardware/size25-six/tidyboard.kicad_pro`.

```bash
set -eu -o pipefail; umask 077; D=$PWD/review/mobile7-k301; W=$(mktemp -d /var/tmp/mobile7-K301-inspect-XXXXXX); export TMPDIR=$W PYTHONDONTWRITEBYTECODE=1
python3 -B "$D/verify.py"            # exact patch round-trip plus numerical receipts, no external DB
if python3 -B "$D/verify.py" --release; then exit 1; fi  # must refuse
mkdir "$W/exact"; cp -a hardware "$W/exact/"; (cd "$W/exact" && gzip -dc "$D/proof/native.patch.gz" | git apply --whitespace=nowarn -)
B=$W/exact/hardware/size25-six/tidyboard.kicad_pcb
sha256sum "$B"; bash "$D/gate.sh" "$B" "$W/check"  # independent production-population whitelist is NOT relaxed
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export CAD_SITE=$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages
export CAM_SITE=$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages
export PYTHONPATH="${PYTHONPATH:-}:$CAD_SITE:$CAM_SITE:$PWD/hardware/tidyboard/tools"
if python3 -B "$D/check.py" "$B" "$W/check" --release; then exit 1; fi
bash manufacturing/size25/gate.sh "$PWD/hardware/size25-six/tidyboard.kicad_pcb" "$W/control"  # separate control geometry gate, not system release
python3 -B review/k301-research/net_gate.py --control --board "$PWD/hardware/size25-six/tidyboard.kicad_pcb" --proof "$W/control" --films "$W/control/films"
python3 -B "$D/area.py" "$W/control" "$W/check" "$B" > "$W/area.json"; cmp "$D/proof/area10.json" "$W/area.json"
python3 -B review/k301-relay/hot.py export "$B" "$W/terminals.json.gz"
FEM_PYTHON=$HOME/.cache/tidyboard-finish95-fteLjc/relief/.git/closure/fem-venv/bin/python
for m in .30 .15; do env -u PYTHONPATH -u LD_LIBRARY_PATH OPENBLAS_NUM_THREADS=1 FEM_BARREL_MM=.018 FEM_SNAP_MM=.0001 "$FEM_PYTHON" -B "$D/hot.py" "$W/terminals.json.gz" "$m" >"$W/hot$m.json"; done
python3 -B "$D/budget.py" | cmp - "$D/proof/budget.json"
python3 -B "$D/trial.py" "$W/regenerated"  # independent recreation from editable footprint and route jobs, not a frozen board copy
```

`trial.py` generates new KiCad UUIDs so independently regenerated native file hashes need their own gate, not reuse of the archived exact-run hashes. `gate.sh` rechecks endpoints/mirror (1+5 coil, 2 COM, 4 NC, 3 NO), actual netlist, physically joined named X2 islands and native connectivity, schema, BOM, DRC/ERC, process geometry, without changing old active `population.py` allowlist. Original full records at `/var/tmp/mobile7-relay/{gate10,gate-control,hot10*.json,area10.json}`. Original area calculation used registered inputs from `/var/tmp/k301-mosfet-engineering-6OGAmC/gate` on the **same hash** control board; no reuse of candidate plots. `proof/check.json` only certifies engineering geometry; assembly/hole process, supplier, thermal, EMC, under-case fit, software, response, SI and system behavior are not newly qualified.

The old `review/k301-selection/verify.py` deliberately asserts no files under `hardware/` changed since `6556828` (except one README); on `606f301` it refuses because of the new robot worksheets/brief already in that input commit. This is not a geometry result. We did not weaken that historical gate: the fresh independent control geometry/film run above passed on `fc8a07c5`; its current [pin receipt](proof/control.json) still marks release false.

Maker files were read locally (no vendor binaries republished). SHA-256 for exact records used:

| URL/file identified in decision | SHA-256 |
|---|---|
| Omron en-g6rn.pdf J182-E1-04 | `f6a0f49195c979383e618351203dc7c189947dbc8fcf8aadcef100d055d34c9d` |
| en-g2rl.pdf J117-E1-17 | `89ce57abbc4b089234dd5e0d9dce7d6ea9e23765fbf01a64d1bf1252d96365fd` |
| en-g5q.pdf J155-E1-16 / en-g5le.pdf K100-E1-08 | `af0b5c1666d6c7d89e0a43ac790304fadcacafb5d215d556098cb918a2e2b4c4` / `faf3b16409722ace13979dec61565d44942894d59509fdaa68a408ed2eba1827` |
| en-g6c.pdf K018-E1-11 / en-g6k.pdf K106-E1-11 | `0fc4e0ef9285b21f8066d0f5d269faa187babef167acabe032da0d9d6d31ed5a` / `25d2046127b3ffa7e7a2047b7467c67587559e8e05111347260d5a892c0bec57` |
| Finder S36EN.pdf / S41EN.pdf | `d8ad30bb0978bb0d33b11530e7e20e555b257eb18d97e3cda2131ea4d2002205` / `888b1e306ee62b0bbc2cb9bf5266b67c57fb398c598cbfc54ea2b580b0d3a37b` |
| Hongfa HFK7-T | `7e13b4605122b35b961897a56d7d02583ff6a0d8bc7ec06f9763c931f21a0023` |
| TI BQ24133 SLUSAF7D / Diodes DMP3007LK3 | `e9edd50ef4421c1e48c2e0b5aa1a840caa013f78f8ea68726006f4b8e2a8203a` / `7a46e02a5c3328ecbeff8e30fdf26a86ab31a601de2ba6b9c8348b60639c0817` |

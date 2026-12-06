# Independent checkout replay — closed snapshot; final winning SHA must be re-evaluated

No waiting for a later revision; the selection lane owns final reruns. All input digests and separate dimensional/CAM/DC verdicts are below. This branch does not change any product PCB or previous evidence hashes.

| PCB SHA-256, engineering source | Stack; geometrical gates | Fresh plotted/named continuity | DC and thermal disposition |
|---|---|---|---|
| `02330efa21136f02870e7faeba9f40fe3d5c5bf420d3c9717f33f4469f8579d7` exact95 from `d82bc9a` | JLC06161H-3313; 9500 / 9494.622714305819 mm²; **6L reference**, not ≤75%; registered profile/drills and actual fitted panel pass | PASS, 1056 native/SCH identities on 322 pure named film islands, 0 opens/shorts; 779/12 PTH/NPTH; 4 unlabelled mechanical islands | Hot host-only screen J530/J611 4.758529/4.752720 V conditional; loaded VCONN fails, physical contact and thermal unsafe to infer. Baseline branch-loss snapshots not temperature. |
| `e3333f2c8eabbab71fd5b42eb5067a9a6de6ed4590333b410428251abb696f7e` six `8fe692c` | JLC06161H-3313; 9050.79 / 9045.41271430582 mm²; **6L**, not ≤75%; per-body overhang and installed panel pass | All pins still on 322 pure components, no native DRC/opens/parity; **enhanced film gate fails**: one isolated .101306 mm² +5V fragment on In3.Cu. Ordinary flash-only/island counting would miss this. | Diagnostic no-assist 4.758774/4.751735 V; J611 falls .985 mV vs like-for-like reference. **Do not accept matched host screen**, even though >4.75. Loaded VCONN fails; thermal not qualified. |
| `22c0cf5e03ed24d48bb6e887b7a0ad3a405d50d69b1d46ef820d92cc1e6a60bb` eight-functional `15cf1d6` | Real named JLC08161H-3313; 7040 / 7034.622714305822 mm² pass ≤75%, all eight physical films registered, **not a qualified installed assembly** | FAIL: 373 refill DRC issues + 418 missing connections; split top TP553.1; 666/12 bores/slots. | Not solved for product voltage: disconnected copper is not a current path. Local R5 film comparisons only. Thermal/force/SI not accepted. |
| `c45a1850d0a81539c24c7e18650016687fb571990ae53f0b409db8d4dd24b701` core `ab5203a`, later worker proof `582edf6` | 7052 / 7046.622714305821 mm² geometrically pass; **FAIL named-stack gate** (custom CORE8-R1 .0175 mm inners, not JLC08161H-3313). Worker’s 248-CAD installed/service extents are diagnostic only. | No accepted JLC compile; core's separate custom-stack actual copper has 149 split nets, 388 missing/709 physical named islands, not 322. | No usable closed positive/return model. No extrapolated power/thermal pass. |

Hot numbers: same supply 4.96 V, Cu at 80°C, 90% sheet, explicit 18 µm nominal barrel sensitivity (manufacturer publishes an average, not minimum), 50 mΩ USB terminals/90 mΩ CM5 terminals, 8.50 A combined, 1.5 A each host, all four orientations, before cable. Shared/host .15/.075 mm² triangular areas (.075 for comparisons); positive/return pack .30/.15 (.15 comparison); vertex snap .0001 mm, strict <20 µA residual. Stage-specific price unknown, not zero. [Full matched results and quotations](COMPARISON.md); [sources, process, coupons, holds](README.md).

## Apply to either future product candidate

In the **new independent checkout**, based on d82bc9a, apply tools without updating hardware from the fab clone. For a candidate without these commits:

```sh
git fetch /home/dctanner/.cache/tidyboard-sub7100-jPco4C/fab size25/fab  # local Git only
git cherry-pick 04d9b0a 3692869 4858e9e 704c239
# If some are already present, cherry-pick only subsequent missing commits; do not revert candidate work.
```

The extra final documentation commit is not needed to run these scripts. **Preserve the full project layout**, including sibling `hardware/{carrier,outputs,servo,usb-argo,battery,guard}` libraries. An isolated project-only archive gave 37 missing-library DRC warnings and new ERC errors; these disappeared in the layout with real original libraries. Do not suppress those checks or copy another board’s reports. Final products must include correctly co-located `tidyboard.kicad_{pro,sch,dru}`; `.kicad_pcb` alone is not a reviewable project. Supported KiCad 10 canonical line/arc single profile, explicit stack and Protel layer extensions (`*.gtl,*.g1…*.g6,*.gbl`, `.gm1`, separate PTH/NPTH). Missing sections, geometry or side libraries should **refuse** rather than be guessed.

```sh
# First export BOARD=hardware/exact95/tidyboard.kicad_pcb, or the nominated 6/8 project path.
B=$(realpath "${BOARD:?set BOARD to the candidate electrical PCB}")
head=$(git rev-parse --short=12 HEAD); sum=$(sha256sum "$B" | cut -c1-12)
W=/var/tmp/size25-${head}-${sum}-independent      # each W* below must be NEW
export CAD_SITE="$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages"
export CAM_SITE="$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages"
export CM5_BOUNDS=/var/tmp/fit-close/cm5bounds.json
export CAD_PYTHON="$HOME/.local/share/uv/tools/print-check-toolkit/bin/python" # build123d 0.11.1
export FEM_PYTHON=/home/dctanner/.cache/tidyboard-finish95-fteLjc/relief/.git/closure/fem-venv/bin/python
# KICAD10_3DMODEL_DIR defaults to /usr/share/kicad/3dmodels (pin each required model hash).
# gate/model source $HOME/.local/share/seeed-kicad-mcp/env.sh internally; do not use Python -O.
bash manufacturing/size25/gate.sh "$B" "$W-cam" || exit 1
FETCH=0 bash manufacturing/size25/run.sh "$B" review/exact95/bom/bom-per-ref.csv \
 /var/tmp/fit-close/cm5vendor/CM5R5-3dsteps.step "$W-model" /var/tmp/model-coverage/cache \
 "${head}:${sum} | inspection only | DO NOT BUILD" || exit 1
FEM_BARREL_MM=.018 bash manufacturing/size25/power.sh "$B" "$W-cam/gate.json" "$W-power18" || exit 1
python3 -B manufacturing/size25/compare_revision.py "$B" "$W-cam" "$W-model" "$W-power18" > "$W-comparison.json" || exit 1
```

`compare_revision.py` takes **four positional paths, including the electrical PCB**; model dir is from `manufacturing/size25/run.sh`, *not* the legacy render folder, and DC dir is from `power.sh`, *not* a single report. Set `BOARD` before running. `gate.sh` / model export use native pcbnew / KiCad 10.0.8 with Gerbonara 1.6.3, Shapely 2 and NumPy; CAD native verification uses separate build123d Python. FEM Python uses NumPy/SciPy/Shapely/triangle; clear KiCad `LD_LIBRARY_PATH`/`PYTHONPATH` for that venv (wrapper does it). Mirror caches locally using lock hashes if these workstation paths differ; do not download board data, upload, or order. CAM gate emits intermediate diagnostics even when final result refuses. A failed or zero-byte `gate.json` or stale report is not a receipt. Power only exits 0 for its limited numerical screen; VCONN/contact/thermal and release can still be unsafe. `compare_revision.py` checks the SHA binding, 322 islands, mask/stack, physically fitted panel, and matched **18 µm** host result, refuses regressions. 20 µm can be run to a separate scratch for sensitivity but cannot replace this matched case. Known positive-control exact95 has tested fresh gate and new STEP overlay; same revision, 248 resolved, 1057 pad witnesses, 35 polarity roles. Seven corrupted fixtures are intentional negative controls, and `check_evidence.py --release` must exit nonzero. Never repair an obsolete revision by attaching its model/film/DC report to a newer SHA.

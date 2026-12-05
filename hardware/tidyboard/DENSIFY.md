# Historical densify fallback — native engineering pilot, NOT RELEASED

This document is for the larger `a895306` fallback. See the [active selected layout](../../manufacturing/minsize/selected/README.md) for current CAD, plots and fixture dimensions.

Open **`hardware/tidyboard/tidyboard.kicad_pro`** on `minsize/densify`. Board SHA-256 `aa0935425bcae73519fb8ec5bc24e602176d626e849bd1265f21ca0e50e81022`, native/plots checkpoint `cd8d3d3`. Same schematic, 275 footprints, six layers, no extra board, no part substitutions, drill-class changes or DRC exceptions. **Do not order, manufacture or operate.** Other branches' or older manufacturing packages, renders, drill/traveler coordinates and test results are not evidence for this PCB. Use only [`checks/densify/`](checks/densify/) for this pilot.

| Native checkpoint | Edge.Cuts dimensions (mm) | What was kept |
|---|---:|---|
| `d2847e3` | 149.5 × 145.175 | Input ECO copper; 15,561.665 mm² |
| `2891601` | 143.5 × 145.175 | Initial low-cost battery interface cut; native DRC clean |
| `56d7d68` | 131.5 × 145.175 | Protection interlock and rotated XT60; native DRC clean |
| `17f4bd0` | 131.5 × 140.175 | Less intrusive connected fallback; saved/refill DRC + parity, fitted module, compiled continuity and inspection package in **that commit** |
| **`cd8d3d3`** | **128.5 × 137.475** | **13,361.49 mm²** material, single regular southern edge; compiled and tested |

The selected native outline runs from `(116.5,68.325)` to `(245,205.8)`, using Edge.Cuts **centreline**, excluding stroke. Material decreases **14.14%**, bounding rectangle **18.61%**. The Seeed MCP read-only inspection reports 128.55 × 137.53 including stroke and 323 net codes including the empty net. **120 × 110 is not achieved**; no global minimum is claimed. A bounding rectangle and the area inside a stepped outline are different constraints.

## What physically moved

* Split the battery wing at protection/charger and fuse/relay interfaces rather than attempting to tile three old board rectangles. Nest the BMS, shunt and power FET copper west 18 mm; move the vertical J203 probe socket separately 4 mm and re-land only its return, temperature and low-current Kelvin branches onto existing endpoints. Charger power stage, relay K301 and Argo remain fixed. The relay is **not** wholesale rotated: J301, the real surface power connections, fuse and battery contacts were the cheaper boundary to move. The low-speed connector logic serving J800 is anchored at Argo's right shoulder; J800 and its long switched tap now move with the power cells.
* Rotate the actual XT60 J201 by 90° to the right-hand edge, move its shunt lead and fuse feed with it, and route the 6 mm F.Cu return through the fuse corridor. F201 moves 6 mm west and 4 mm south. Preserve the charger/protection switching loops and the unaltered BMS local shunt/Kelvin artwork; no new vias on this pilot. The relay/guard terminal J301 shifts +1.7/+2.5 mm; electrical feed and return are the real plated pads even when its header is not fitted.
* Interlock the top servo converter, bottom OKR and bottom guard **3 mm right and 5 mm up**, with their local hot-loop conductors and power pours. J800 follows that motion. J530, J610, J611, HDMI, both CM5 sockets, four CM5 posts, keepouts and high-speed routing remain fixed. Adjust the 5 V bridge, located GPIO/3V3 crossings, short charged-battery interface and servo taps rather than rip up RF. The 12 V witness land and via group shift north together independent of the lateral movement; it remains a real plated copper path.
* Pilot search included individual −11…−30 mm BMS-X / +15…−40 mm BMS-Y moves, varying the fuse/pack connector independently. Tested competing outlet orientations and real pad/copper below them, then shifted regulator/guard cells across both faces (4…10 mm lift and 1…8 mm lateral). Examples rejected on actual native reports: −20/−7 mm BMS collided with Q101/R101, J401 and the relay return; 9…10 mm regulator lift collided with Argo-side hardware and copper; a 5 mm lateral interlock hit F500/C113/Kelvin copper. Counts from isolated search did not certify acceptance. The previous unconnected battery-block search in `COMPACTION.md` is not this board.

## Revision-specific checks

* [`drc-baseline.json`](checks/densify/drc-baseline.json), [`drc-saved.json`](checks/densify/drc-saved.json), [`drc-refill.json`](checks/densify/drc-refill.json): all-severity **0 findings, 0 opens, 0 schematic parity discrepancies** with project libraries/rules. `cam.txt`: physically compiled six Gerber copper films, PTH/NPTH separately, **1,056 numbered pin identities, 322 named nets, 664 plated + 12 nonplated hits/slots, 0 opens/shorts**. Four exempt non-net islands are two standalone GCT shell lands and two XT pegs; no named circuit omitted. Exact 13 Gerber layers plus Excellons/job in `inspection-only-cam.tar.gz`, member hashes in `cam.sha256`. `inspection.json`, drill and label/pin map: 676 drill registrations, 284 distinct fill/cap holes retained, 999 paste openings, no screened 80 μm area-ratio flags.
* [`geometry.json`](checks/densify/geometry.json): same coordinates, classes, widths, layers, drills, endpoints and arc midpoints for **885** paired USB/PCIe/HDMI native primitives. Independently, zero added/removed differential **plotted** copper on each layer; zero difference on the two ground reference artworks within 0.6 mm of the projected union of those nets. `carrier.json` also checks against the source PCIe and HDMI mapping. Not a claim that the inherited escape/return geometry is ideal, or that interfaces passed a live link test.
* [`fit.json`](checks/densify/fit.json) on the privately measured CM5R5 bounds: unchanged four-post/4 mm module stack; zero modeled port/body/approach objections, including the 24 mm × 45 mm XT60 straight plug sweep with 30 mm total grip allowance transverse to it. Pre-latch PCIe; only +0.050 mm nominal open-latch budget. Vertical J202 / J401 / J800 still need wire-exit and installed-height review near the adjacent parts named in the report. Pin identities and legend strings checked against the native pads and plotted drill/land traveler. No physical parts mated or measured in this lane.
* New battery M3 NPTH centres and distances are in `geometry.json`: H1 `(241,178)`, H2 `(164,199)`, H3 `(241,134)`, H4 `(161,134)`; old centres `(259,204),(161,204),(259,134),(161,134)`. Minimum bore-to-edge material **2.4 mm** (centre-to-edge 4 mm); minimum centre-to-neighbour footprint bbox **4.58 mm** across the four holes. Retain four mechanical supports and reserve ≥3.25 mm radius for nominal head/tool around each. A legacy 98 × 70 mm case **will not fit**. A proper enclosure must support connector insertion force/torque and the hefty bottom OKR; test relief, deflection, bottom height, switch, cable bends and heatsink access. These are not signed load ratings.
* [`compact-power.json`](checks/densify/compact-power.json) measures connected width-controlled copper, not pin spans. Q202–J301 6 mm return **77.334 → 70.017 mm**, twin +5 V bridges **17.990 → 16.491 mm**, 12 V converter → guard **56.524 → 54.168 mm**. Tradeoff: J301→TP900 becomes **20.253 vs 12.665 mm**, and the hot 80%-thickness chain excluding devices/harness grows from **38.031 to 39.126 mΩ**. The improvement is physical size, not lower losses everywhere. `pack-mesh.json` uses actually refilled via/planes registered to U510; `pack-loops.json`: 11 A fixture allocations **472.1 / 530.5 mV** vs 550 mV (U500/U510), not a bench result. `distributed.075.json`/`.30.json` exercise both ports, 8.50 A incl. CM5/accessories, all orientations and hot mesh corners. At the 4.96 V source floor the finer hot case gives **4.771/4.759 V VBUS**, but only **4.716/4.614 V VCONN**. No release: dynamic regulation/efficiency at minimum delivered pin voltages, protection SOA, short interruption, thermal/airflow, 4 mm socket land/contact sharing/current, plating/ordering and supplier authorization remain unresolved. See `manufacturing/final/INTEGRATED-ECO.md` for the hold definitions, not a transferable release or BOM traveler.

## Reproduce without overwriting the working native design

KiCad 10.0.8, Shapely 2.2.0, Gerbonara 1.6.3; NumPy/SciPy for the LV sheet mesh; `triangle` for the host mesh. Use the same installed dependencies with `PYTHONPATH` as required. In this checkout:

```sh
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export PYTHONDONTWRITEBYTECODE=1
H=hardware/tidyboard; T=$H/tools
W=$(mktemp -d "$PWD/.git/densify-replay.XXXXXX"); export TMPDIR="$W"; mkdir -p "$W"/{base,out,old-cam}
for e in kicad_pcb kicad_pro kicad_dru; do git show d2847e3:$H/tidyboard.$e >"$W/base/tidyboard.$e"; done
python3 "$T/densify.py" "$W/base/tidyboard.kicad_pcb" "$W/out/tidyboard.kicad_pcb"
cmp "$W/out/tidyboard.kicad_pcb" "$H/tidyboard.kicad_pcb" # byte-identical replay tested
bash "$T/validate_densify.sh" "$W/validate" "$PRIVATE_CM5_BOUNDS"
tar -xf manufacturing/final/inspection-only-cam.tar.gz -C "$W/old-cam"
python3 "$T/densify_audit.py" "$W/base/tidyboard.kicad_pcb" "$H/tidyboard.kicad_pcb" "$W/old-cam/cam" "$W/validate/cam"
python3 "$T/host_copper.py" "$H/tidyboard.kicad_pcb" "$W/copper.json.gz"
for a in .30 .075; do "$TRIANGLE_PYTHON" "$T/host_fem.py" "$W/copper.json.gz" "$W/distributed$a.json" "$a" --distributed; "$TRIANGLE_PYTHON" "$T/host_fem.py" "$W/copper.json.gz" "$W/stress$a.json" "$a"; done
```

The source for this postprocessor is the **final joined native** pinned above, not a screenshot or a block-only proposal. Native DRC + plotting need the complete named project (and relative symbol/footprint libraries). CAM timestamps may vary; compare the actual film geometry and extracted connectivity. No push, supplier upload, order or energized test.

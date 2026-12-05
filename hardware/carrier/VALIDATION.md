# Carrier block: native + CAM validation

**Block checks pass; not a manufacturing release.** No claim of a tested combined board, battery safety, usable bare carrier, 5 Gb/s host, or thermal/EMC/USB qualification.

| KiCad 10.0.8 full-severity check | 02f4280 derivative | Current |
|---|---:|---:|
| ERC errors / warnings | 3 / 52 | **0 / 96** |
| DRC errors / warnings | 766 / 32 | **0 / 0** |
| Unconnected / schematic parity | 49 / 0 | **0 / 0** |

All 96 ERC warnings are `isolated_pin_label`: one named global terminal on one physical passive connector pad. The USB/UART and many unused Argo IO names intentionally remain; there are no other local devices on these signals. They are not internally open circuits. Re-evaluate each required net in the *integrated* schematic. No power flags, virtual supply drivers, ERC/DRC exclusions, severity changes, buried vias, microvias or hidden unrouted nets. Compare native JSON in `validation/` to its historical versions in `git show 02f4280:hardware/carrier/validation/...`. See [baseline forensic analysis](BASELINE-AUDIT.md) and [endpoints and limitations](INTERFACES.md).

## Physical audit

* Board inventory: 2 DF40HC(3.0)-100DS-0.4V(51) sockets + one four-NPTH board-only footprint; 73 B.Cu track segments, 57 through vias and 3 filled inner zones. Seeed MCP `kicad.get_pcb_statistics` independently returned 3 footprints, 73 segments, 57 vias, 3 zones, 6 layers. CLI DRC was run with zone refill AND parity, not from counts cached by an importer.
* [Hirose DF40 catalog via C424649](https://www.lcsc.com/datasheet/C424649.pdf), catalog p.6: HRS 684-4151-0 51, 22.6 body, 19.6 pin-1 to pin-99 span, 0.4 pitch, 0.2 ±0.02 land width, total toe-to-toe 3.78 and heel-to-heel 2.38 mm → lands 0.20×0.70 on row centers 3.08 mm apart. Plain HC has no reinforcing tabs. Both land banks checked including asymmetry relative to module holes. Catalog recommends 0.12-mm stencil, 80% aperture area; actual B.Paste flashes 0.178886×0.626100 (=80% of copper). B.Mask flashes expand each land 0.05 mm → 0.30×0.80 with rounded corners, nominal mask web 0.10 mm. Require fabricator confirmation of registration, paste release, flatness and first-article fit. Datasheet SHA256 `b806e4a9a488507525fbc3174b2ad9273a08efcd24d151c45a3ccb3db540e19f`.
* Independent datum: [Raspberry Pi CM5IO Rev 2, RP-008099-DD-1](https://pip.raspberrypi.com/categories/1098-design-files), ZIP SHA256 `48b14a6757b0edc0ac110331445f35a4212b5ce432bdcec6605c99431b59496b`. `--official` validates native board hash, all 200 centers against `Module1`, all named functions against official board net aliases and all 51 grounds; 02f4280 is separately compared for all pad numbers/net identities. Module +1.8 V outputs pins 88/90 intentionally unused. CM5 power and USB usage: [CM5 datasheet §§2, 4](https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf).
* **Actual plotted topology**: `audit_cam.py` unions flashed apertures, stroked traces and region polygons on each of six independent Gerber images. It subtracts physical holes and joins overlapping annuli between layers *only at actual 0.30-mm plated Excellon drills*. It compares physical islands against 200 labeled positions from CSV, independently of X2 net metadata; checks X2 pad/net names separately. Four 2.70-mm unplated holes at the official mounting grid, 57 plated throughs, 200 B.Cu/200 mask/200 paste lands, 143 distinct conductive nets, no opens, shorts or orphan copper. Coordinate convention: native Y down, Gerber Y up; all exports absolute. Not a general Gerber viewer: parser deliberately limited to these output primitives. Composer must validate actual post-merge CAM products again.

## Six layers and high-speed design rules

Carrier-only impedance planning baseline is JLCPCB's published **JLC06161H-2116A**, nominal finished 1.6 mm, **1 oz outer / 0.5 oz inner**, ENIG and green mask. [JLC stack tables](https://jlcpcb.com/impedance). Copper thicknesses modeled 0.035 / 0.0152 / 0.0152 / 0.0152 / 0.0152 / 0.035 mm. Surface prepregs 2116×1 0.1164 mm; L2–3 and L4–5 cores each 0.13 mm; L3–4 central 2116 0.1164 + core 0.700 + 2116 0.1164 = 0.9328 mm (equivalent thickness in KiCad). Mechanical finished thickness includes press/process tolerances. L2 & L5 are the GND references; L3 spare; L4 local `+5V`. No splits in carrier-only reference under the pair launches. No impedance-agnostic inner escape layers provided.

* Min trace/space 0.20/0.20 mm; through drill ≥0.30, via ≥0.55 and annulus ≥0.125 mm; drill/copper ≥0.25, copper/edge ≥0.5. B.Cu socket lands 0.40 pitch allow 0.20 copper/0.20 space. Nothing routed between adjacent lands. No via-in-pad: all 57 holes offset and tented. Pins → current-sharing bus → one barrel per 5 V pin → plane; ground via per ground pin. Validate rail temperature/drop and connector limits under simultaneous load.
* Native `USB90` + `.kicad_dru` enforce only top/bottom microstrip, 0.20-mm traces, nominal 0.25 gap (0.20–0.27, including socket launch), max 0.15-mm P/N skew *per pair*, engineering limit 2 mm uncoupled. In a disposable rule probe, a 0.31-mm wide, 3-mm long unmatched inner-layer USB30_D_P line triggered width, outer-layer, per-pair skew and uncoupled findings. These classes remain active but there are **no USB traces** until parent routes the socket pads to their destinations.
* `estimate_usb.py`: quasi-static odd-mode 2-D field estimate for copper t=0.035, h=0.1164, 0.20 width / 0.25 gap, nominal Dk 4.2, 0.010 mask Dk 3.5; gives 89.09 Ω at 5 μm mesh and 90.78 Ω at 2.5 μm (not a measured tolerance bound). Ignores etch trapezoid, frequency dependence, glass weave and launch discontinuities. For USB order **90 Ω differential controlled impedance**, actual fabricator field-solved line/space, coupon/TDR and board-level eye testing. A DRC or scalar model is not a USB-compliance result.
* **2 oz mismatch is a gate:** sibling high-current blocks recommend ≥2 oz outer copper. This *real 1 oz reference* is not a claim that their 10 A path passes at 1 oz, or that 2 oz fits the same impedance model. Obtain one shared stack/copper specification, update rules and artwork (both current loops and USB) and re-run validation before ordering. Never change plating weight by a purchase-note substitution. If thicker copper is required, get JLC's offered 6-layer/2 oz stack & design rules for the actual order, confirm 0.4-mm-pitch socket solder-mask/copper feasibility and recalculate geometries. Do not carry this 1 oz field estimate forward.

## Repeat

From `hardware/carrier/`, with a complete git clone containing `02f4280`, KiCad/pcbnew 10.0.8, and Python with Shapely ≥2. `rebuild.py` reconstructs source only in this directory and `.work/`; `check_interfaces.py` audits the checked-in source without editing it. Generated reports/plots are isolated in `.work/check/`. Use a separate Python executable in `CAM_PYTHON` if Shapely and KiCad bindings have different Python environments. Optional official input is a read-only independent check, not a generation dependency.

```sh
. "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export KICAD_CLI=/var/tmp/tidyboard-argo-k10/cli  # or working kicad-cli 10.0.8
/usr/bin/python3 rebuild.py                      # optional; byte-stable tested with 10.0.8
CAM_PYTHON=python-with-shapely /usr/bin/python3 check_interfaces.py --official /path/to/CM5IO.kicad_pcb
# Optional: use Python with numpy/scipy. Units mm.
python3 estimate_usb.py --mesh .0025
# Full native ERC reports warnings (exit 5 if --exit-code-violations); no error filter by default.
"$KICAD_CLI" sch erc --format json -o .work/manual-erc.json carrier.kicad_sch
"$KICAD_CLI" pcb drc --refill-zones --schematic-parity --exit-code-violations --format json -o .work/manual-drc.json carrier.kicad_pcb
```

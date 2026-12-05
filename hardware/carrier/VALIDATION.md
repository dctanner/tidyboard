# Native validation — carrier-only integration stage

**Do not fabricate, fit a CM5, or connect a battery.** This is a valid editable KiCad project; it is not a DRC-clean, electrically finished board. All values below are from KiCad 10.0.8 (not system KiCad 9, which cannot load the unmodified upstream source). The upstream project warns that its KiCad conversion may not match the OSHWLab design.

| Native check | Unchanged Argo v2 export | This carrier |
|---|---:|---:|
| XML netlist | loads; annotation warnings | loads, no annotation warning |
| ERC | 743 findings | 55: 3 errors (power inputs not driven), 52 warnings (single-pin labels) |
| DRC rule findings | 1130 | 798: 766 errors, 32 warnings |
| DRC unconnected | 4 | 49 |
| DRC schematic parity | 284 | **0** |

The original counts were obtained without refilling the original cached zones. The derivative zones were refilled and saved before final checks. No ERC/DRC exclusions were added and no rule limits reduced. The 3 ERC errors are GND, +5V and +3V3 not driven in the stand-alone carrier (the passive sockets have no model of the powered CM5 and the power circuit is deliberately absent). Address the real power sources in the combined design, not blanket flags. Unused and pending interface labels account for the warnings. DRC counts can saturate at KiCad's per-class reporting limit; a count is not an exhaustive enumeration.

Remaining DRC classes: 499 clearance, 199 track width, 30 starved thermal, 21 dangling tracks, 18 courtyard overlaps, 14 edge clearance, 4 annular width, 4 padstack, 4 isolated copper, 2 plated holes inside courtyards, and one each of text thickness, text height and library footprint mismatch (retained U7 differs slightly from U11's same-named source land pattern). In particular, the upstream project prescribes a 0.20 mm min track width/0.20 mm netclass clearance while its existing dense routing uses smaller features. Do not lower limits to obtain a green report; reconcile copper, fab capabilities and the impedance-controlled stack. Upstream 3D models under `EASYEDA_MODELS/` were never supplied; the derived local 2D library is not a validated 3D assembly. Validate manufacturer land patterns, especially mirrored/rotated small packages and the Hirose interfaces.

The IO sheet now correctly connects LIS3MDL U24 pin 4 to a dedicated 100 nF C82 to GND (not +3V3) and pins 2/12 to GND, per [ST LIS3MDL datasheet, Table 1 and §4.1](https://www.st.com/resource/en/datasheet/lis3mdl.pdf). C81 remains local 100 nF Vdd bypass. Review/add local 1 µF low-frequency bulk and connect capacitor/IC grounds at integration. Independently check electrical behavior of retained EasyEDA circuits (including LSM6DSV16X strapping); inheritance and parity are not proofs of correctness.

## Reproduce

Run from this directory in a matching KiCad 10 CLI/`pcbnew` environment. For a read-only validation omit `--save-board`. `--exit-code-violations` returns 5 on this intermediate board for both rule checks, **as expected**. Full native JSON reports are archived in `validation/` (`gzip -dc` to read); the XML netlist can be regenerated.

```sh
kicad-cli version
kicad-cli sch export netlist --format kicadxml -o /tmp/carrier.xml carrier.kicad_sch
kicad-cli sch erc --format json --exit-code-violations -o /tmp/carrier.erc.json carrier.kicad_sch
kicad-cli pcb drc --refill-zones --schematic-parity --format json --exit-code-violations -o /tmp/carrier.drc.json carrier.kicad_pcb
python3 check_interfaces.py                 # uses the CLI in PATH, or set KICAD_CLI
python3 check_interfaces.py --csv /tmp/cm5-pads.csv
cmp cm5-pads.csv /tmp/cm5-pads.csv
```

The interface audit checks 200 PCB pads against native schematic export, explicit port/rail pin maps, deletion of the named MIPI, USB and 1S parts and legacy nets, and unchanged PCIe/HDMI track/via geometry. Result: PASS, 510 upstream copper primitives preserved. Board inventory: 29 footprints (28 schematically linked plus board-only CM5 hole pattern), 6 copper layers, 482 track arcs, 429 straight segments, 158 vias, 6 zones. New connector blocks must still be netlisted, placed and routed as part of the complete board.

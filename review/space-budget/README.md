# What occupies the 91.7 × 98.7 mm carrier?

**Active [harness-fused engineering board](../../hardware/size25-six/tidyboard.kicad_pro):** PCB `fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a`, unchanged outline. Only F201 was removed from the PCB; all builds now require the [pack-side harness fuse and covered holder](../harness-fuse/HARNESS.md). None of the optional features below has been removed. Compare the [before map](baseline/section-map.png) with the [current map](current/section-map.png).

![Current top and underside placement budgets by circuit](current/section-map.png)

## What the colors measure

The reference has 9,045.4 mm² of laminate and two placement faces. For every fitted reference we take its native courtyard **union** the XY bounding box of its registered fitted STEP body, clipped to the PCB. This includes lands/courtyard clearance where available, rather than just shading an IC body. Axis-aligned model boxes conservatively bound nonrectangular and rotated parts. We count each site on its component face; a through-hole part's opposite-face leads, soldering and tool access are real constraints, but not charged a second site. Bottom view is mirrored so you are looking at that face. Large boxes here are measured placement envelopes; these colors do **not** represent copper pours or exact silhouettes. The fitted render uses actual library/catalog or drawing-derived solids plus the official CM5R5, not colored boxes.

- **Top:** 3,071.8 mm² of placed envelopes / 9,045.4 = **34.0%**. **Bottom:** 3,191.2 mm² / 9,045.4 = **35.3%**. Union across the two separate faces: 6,263.0 mm² / 18,090.8 = **34.6%**. Neither this nor the uncolored fraction says how much FR-4 can be cut away.
- Within a section and face, overlap is counted once. Between sections there is 238.4 mm² of overlap, mostly low parts beneath the CM5. Do not sum the section values as if they partitioned the dielectric. Zero fit/DNP parts, service test lands and non-fitted holes are not counted; chassis/CM5 bores are marked for orientation.
- Uncolored material carries signal escape/return paths, heavy positive **and return** copper, heat spreaders, isolation, mounting loads and plug/tool access. **Neither extra layers nor deleting passives automatically frees board area.**

## Section budget, largest first

All figures are mm² of **component placement**, rounded to nearest mm². They are not percent-of-cost or potential board-area reductions. [Exact figures](current/sections.csv) · [every fitted reference and its electrical section](current/parts.csv).

| Section | Top | Bottom | Combined | What drives it |
|---|---:|---:|---:|---|
| A · CM5 and sockets | 0 | 2,200 | **2,200** | The installed 40 × 55 mm module covers 24.3% of one face. CN1/CN2, ~99 each, sit *inside* that projection; they are not another 198 on top. Some other low parts fit beneath the module. |
| C · Pack input, BMS, taps | 777 | 0 | **777** | XT60 J201 **312**, balance plug J202 **90**, protector U201 **63**, dual-temperature plug J203 **60**, plus shunt and two protection FETs. Former bottom-side F201 **119** is no longer fitted. |
| B · 3S charger + adapter | 514 | 15 | **529** | J401 adapter connector **84**, two TO-220 input FETs Q101/Q102 **~51 each**, L101 **37**, U101 **32**, input/bias/filter and current-sense components. |
| K · Video, expansion, sensors, local controls | 304 | 208 | **513** | microSD J104 **94**, PCIe flex J101 **84**, micro-HDMI **64**, keyed I²C J103 **55**. The FPC and card reader overlap the CM5 in plan; insertion and service still take space. |
| D · Charge/run transfer + reverse blocking | 502 | 0 | **502** | K301 alone is **380**, the largest discrete part; the rest includes its coil suppression/drive and Q301/U301 reverse-current block. K301 selects charge *or* run; not a removable convenience switch. |
| H · ARM, undervoltage warning & shutdown | 0 | 481 | **481** | Q900 pack switch **78**, always-on regulator U900 **63**, ARM switch **58**, timer C905 **44**, comparator/logic and surrounding parts. |
| G · Servo cutoff, return-energy handling & data | 150 | 300 | **450** | Motor-side C911 **102**, D902 **65**, servo connector J800 **64**, plus eFuse, bleed and half-duplex interface. Bulk remains on the motor side when disconnected. |
| I · Two powered USB hosts & controls | 384 | 30 | **414** | HS-only J530 **90**, SuperSpeed J611 **79**, their two VBUS capacitors **~42 each**, attach switches, CC logic and mux. |
| F · Regulated 12 V servo rail | 356 | 0 | **356** | C510 **86**, L510 **70**, C526 **58** dominate U510 (**24**). Layout also needs short switching loops and real thermal copper. |
| E · Regulated 5 V system rail | 0 | 187 | **187** | U500 converter module **98**, C500 **44**, separate branch fuse F500 **27**. The component metric excludes the wide 5 V/ground distribution area. |
| J · USB service/flashing | 85 | 8 | **93** | J610 **85** plus two CC resistors; this is the service port, not either powered host. |

## Implemented: F201 moved to the required harness

F201's input-board site measures **7.23 × 16.49 mm model/courtyard bounding span** (**119.22 mm²** placement envelope). Its location is on the underside, just inboard of the south-facing pack connector. Moving the holder **and its required protective element** to a pack-positive inline harness removes a board mount and the under-board fuse-puller stroke. The bare-board area saving is **0 mm² until re-layout**; 119.22 mm² is the retired underside site. The [local geometric audit](../harness-fuse/proof/local-area.json) finds only **66.29 mm²** of it clear of explicit bottom metal and neighboring component courtyards; even that is not guaranteed usable without thermal and routing checks. The harness gains its own holder, insulation and service volume. J201, K301, and the return/shunt network still constrain the same region. Keep F500 on the 5 V branch and keep the BMS, tap protection, temperature sensing and motor guard. Do not infer a safe fuse rating from the word ‘smaller’: size the DC-rated harness fuse/holder and wire against the actual continuous/peak loads, inrush, least-rated conductor/termination, fault interruption and coordination. Put it at the battery end, before the accessible pack lead; no unfused harness option.

## Keep the features, simplify the hardware first

1. **Use the freed bay to reduce a dimension, not just the part count.** Try bringing J201 and the fused positive/return routing inward, then move the relay and shunt as a current-path group. Nearby HDMI still pins the south edge and J530/J610 pin opposite edges. Compare 1/2/3 mm edge moves on actual copper with plug grips and screw support. On the straight portions a **1 mm full-edge move is only ~92–99 mm²** before corner/overhang effects. Rerun complete CAM and connector-load checks; do not count the old fuse site and edge move twice.
2. **K301 was evaluated; keep the incumbent.** [Routed relay and solid-state comparison, current decision](../k301-selection/README.md). K301 plus coil R301/D301 still occupy **424.87 mm²**. The rejected TE layout measured 218.12 mm² as a group but only **12.24 mm²** net top clearance in the fixed-window, 0.25 mm-halo film/drill/fitted-site comparison (**13.31 mm²** in the earlier looser retired-window screen), and **zero through-clear area**. It could not qualify both throws; opposed FETs need additional bias, exclusion, fault response and heat spreading. The highlighted incumbent K301 in the refreshed map is unchanged: **0 mm² actual K301 saving**. Don't double-count the earlier F201 ECO.
3. **Concentrate the five battery TO-220 FETs.** Q101/Q102, Q201/Q202 and Q301 together are ~255 mm² of placement and require through-holes. Modern power-SMD variants could reduce body height and assembly steps; the charger input, pack protection and reverse block are *not interchangeable roles*. Compare hot RDS(on), SOA/fault time, Kelvin routing, pad/copper thermal area and qualified cost, not just body size. Do not shrink fault paths on the assumption of a low average robot load.
4. **Consolidate interfaces before changing layers.** A dedicated keyed accessory harness could combine J103 I²C and J105 SPI/GPIO (about 89 mm² **before** any replacement). Keep fan power distinct to prevent cross-mating. A commissioning fixture for J610 can return an edge for other ports, if every eMMC unit remains flashable/recoverable. Moving to lower-profile bulk caps is a height/assembly opportunity, not a capacitance reduction; C911 energy/ESR on the motor side must be requalified. These are six-layer experiments; the existing 25% condition for an eight-layer upgrade still applies.

## Feature-removal menu, ranked by gross candidate site area

These are **alternatives for a product decision**, not implemented cuts. Gross = union of that option’s component sites on each face. The second number discounts area **still covered by other fitted components on the same face**, including the overlying CM5. No number includes added replacement circuitry, off-board parts or a reroute, and none promises the outline shrinks by that amount. Rows overlap where noted. F201 is already addressed above and is excluded from the options below. [Exact reference lists and calculations](current/options.csv).

| Rank | Option | Gross / not shadowed (mm²) | Consequence / replacement required |
|---:|---|---:|---|
| 1 | Use a qualified externally protected pack **and** external charger | **1,419 / 1,419** | Largest system change: loses requested onboard charging, balancing and independent BMS; requires equivalent documented external protections and charge interlock. Keep harness fuse, guarded disconnect, reverse isolation and a compatible pack. Includes #2: **do not add**. |
| 2 | Move only charging off-board, retain onboard BMS | **953 / 953** | Remove adapter/charge section and replace the charge/run transfer by a verified RUN path. No on-board balance-charging promise. Keep pack monitoring, taps, BMS FETs and reverse block. |
| 3 | Remove the complete regulated 12 V servo function | **805 / 805** | Deletes conversion, motor cutoff/energy absorption, and interface only **if there is no onboard motor output**. Removes a core requested function. External motor supply is a different architecture, not a bare-pack jumper. |
| 4 | Drop the SuperSpeed powered host entirely | **207 / 177** | Violates the two-host requirement and loses SS. A downgrade to HS-only could keep the port, but its connector, safe CC/VBUS control and port power still need space; don't claim 207 for a downgrade. |
| 5 | Drop the second, HS-only powered host | **206 / 206** | Only one host remains. Excludes shared host-enable pulldown. |
| 6 | eMMC-only CM5: delete microSD and card power circuitry | **123 / 0** | Loses Lite boot media. Site is under the module: frees low-profile routing/placement and card access, **not** the module silhouette. |
| 7 | Replace dedicated J610 flashing port by factory pads/fixture | **93 / 93** | Preserve nRPIBOOT, D+/D−, safe service behavior and a tested recovery workflow. A field user loses plug-in recovery. Pads and fixture are not free. |
| 8 | Omit PCIe FPC | **84 / 0** | No flex expansion/NVMe. Under-module connector; frees escape/flex-access space, not an 84 mm² exterior cut. |
| 9 | Headless-only: delete micro-HDMI and its dedicated 5 V output stage | **83 / 83** | No wired display. Especially useful for freeing a real exterior edge and high-speed routing corridor. |
| 10 | Delete external I²C header only | **55 / 55** | Internal sensors can stay. Removes external keyed accessory port. |
| 11 | Delete fan header | **42 / 42** | Only if an alternative cooling solution is validated at the actual load and fan-fault condition. Not a free saving on this board. |
| 12 | Delete SPI/GPIO header | **34 / 34** | Expansion wiring lost or needs another connector. |
| 13 | Delete both motion sensors and local passives | **30 / 29** | No onboard IMU/magnetometer; I²C bus still available. |
| 14 | Delete CM5 status LED circuitry | **22 / 22** | Loss of power/activity indication; poor first cut. |

**Recommended choice if this is a headless, eMMC robot and the two hosts, charger and servo stay:** keep recovery until a fixture exists; first evaluate HDMI, then unused external expansion, then microSD for low-profile space under the CM5. Approve feature cuts separately. The two highest-leverage architecture changes are the *charger/transfer path* and *motor power path*, not the LEDs.

## Reproduce

Source the KiCad 10 environment and make Shapely 2 and Pillow available on Python’s path. Run `python3 review/space-budget/area.py`, then `python3 review/space-budget/draw.py review/space-budget/current/map.json review/space-budget/current/section-map.png`. The default input is the active harness-fused copper/BOM/solid-fit/pose set. The frozen pre-ECO evidence remains in `baseline/`. For a changed layout supply `--board`, `--bom`, `--boxes`, `--poses`, and `--out` for **the same exact design**. `area.py` rejects stale model hashes, population mismatches and misplaced model refs. Private fitted render images are optional inputs to `draw.py --photos DIR --private-out FILE` and are not redistributed here.

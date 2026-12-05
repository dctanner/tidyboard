# 3S battery board — engineering prototype A

Open `battery.kicad_pro` in KiCad 10. The schematic, symbols, copper, board outline and footprint links are native files. This is a **standalone 106 × 78 mm board**, not copper integrated into the carrier. J301 supplies the carrier converters. No firmware, I²C, USB-C receptacle, PD contract or host boot is needed for battery safety. **Not released for fabrication, live-pack testing, unattended charging or protective certification.** The target is 9 A continuous, 11 A transient (one second) at the board output; these are design targets, not measured ratings.

### Full-load operating floor: 9.0 V loaded

The 9 A continuous / 11 A for ≤1 s allocation applies only at **≥9.0 V under load at the downstream converter inputs**. A 9 V reading at the raw XT60, or with no load, is not sufficient: allow for the fuse, relay, FET, shunt, PCB and harness drops. At the 85% assumed downstream efficiency, 43.08 W on 5 V (including VCONN) plus 24 W continuous / 36 W peak servo needs **8.77 A / 10.34 A at 9.0 V**, but **9.40 A / 11.08 A at 8.4 V**; neither full-load case is allocated at 8.4 V. The continuous headroom at the floor is only 0.23 A. See `DESIGN.md` for the protection boundary.

**Rev A has no automatic 9 V low-bus cutoff or CM5 low-battery warning.** The carrier must monitor the loaded supply, shed/limit servo and peripheral loads and shut down the CM5 *before* the floor is reached, with enough reserve time/voltage for shutdown. A separate qualified hardware supervisor/disconnect must enforce the floor if software fails; do not operate at full load on the assumption that the BMS will do this. No autonomous battery-powered product operation until the policy is implemented and verified with load transients.

### Interfaces — connector pin numbers, not wire colours

| Port | Board side | Mating requirement |
|---|---|---|
| J201 | XT60PW-M, **1 = raw B−, 2 = raw B+** | Protected/shrouded female XT60 on removable pack. 15 A MINI blade fuse F201 immediately after the PCB contact. ALSO fuse the positive battery lead near its source; the board fuse cannot protect an upstream crushed cable. |
| J202 | JST XH B4B-XH-A, **1=B0/lowest, 2=B1, 3=B2, 4=B3/highest** | Only ordered cell taps, ascending 0/one/two/three cells. No load current on these four wires. Do not infer compatibility from plug fit. Each tap has its own 33 Ω sense/balance resistor. |
| J203 | JST PH B4B-PH-K, **1=charger TS, 2=GND, 3=BMS TS, 4=RAW_NEG** | Two separate, electrically insulated Semitec 103AT-2 probes, 10 kΩ at 25 °C (1% recommended). Capture both against the pack surface with nonconductive retention and strain relief, away from converter/relay heat. No shared conductor or chassis bonding, even if using a commercial pack with its own sensor. An ambient or PCB-mounted sensor is not a substitute. |
| J101 | JST VH 2-way, **1=+15 V, 2=GND** | Dedicated keyed, regulated 15 V ±5%, isolated, current-limited 3 A SELV supply. No USB charge input. Never apply a nominal 19/20/24 V laptop supply. |
| J301 | Phoenix MKDS 3/2-5,08, **1=+PACK_PROTECTED, 2=GND** | Wire to the converter inputs only; use keyed/covered enclosure feedthrough. This is not a charge input. Both USB-C ports remain available as peripheral **outputs** on the carrier. |

**Power path.** In RUN, battery positive passes F201, K301 COM→NC, and Q301/LM74700 forward ideal diode to J301. Battery negative reaches GND *only* through R201, Q201 and Q202 (opposed body diodes). BMS/sense ground must be insulated from USB shields, chassis, earth, charger and downstream test equipment. Adapter insertion energizes K301: the changeover contact opens RUN and instead joins FUSED_POS to the BQ24133 charge sense/output node. Charge current returns via the same BMS disconnects. The adapter does **not** power the carrier in this mode. LM74700 prevents steady reverse current into the pack in RUN; finite turn-off transients/leakage and component faults are not excluded. The open RUN contact isolates the load during charging. ACFET/RBFET isolate a rejected adapter. No firmware-controlled bypass or raw-pack export is provided.

Shut down the CM5, disable the servo and turn the system off **before** plugging or unplugging the adapter. Not a seamless UPS. Unplugging it can instantly restore the bus. Do not hot-mate the two battery connectors independently under load; use a supervised keyed pack tray/harness to constrain sequencing and prevent mismatched packs. Attach both probes before operation. Use a current-limited cell emulator to qualify the sequence before specifying a production tray. Removing *only* the XT60 with taps still installed is not a safe service disconnect. Remove adapter, XT60, taps and probes before service. Power-FET tabs are live drain metal: no conductive heatsink or bracket without verified isolation.

### Which batteries?

Purchase **one factory-built 3S1P conventional LiPo**, 11.1 V nominal, **4.20 V/cell** CC/CV, 12.60 V pack full. Require actual pack documentation permitting ≥2.4 A charge, termination at about 0.2 A, ≥9 A continuous / 11 A pulse discharge, 5–40 °C charge envelope, and the over/undervoltage backup thresholds in `DESIGN.md`. Project purchasing window: **3.0–5.0 Ah, ≥5C continuous and ≥1C charging**. At the smallest size, 9 A is 3C, 11 A is 3.67C and the conservative charge-current envelope is ≤0.8C. This also accommodates a 15 A fuse, but neither fuse nor advertising certifies cable current. Require ≥14 AWG main harness or separately qualified equivalent, appropriate contacts, and physical pack space for two probes. Do not extrapolate motor-discharge C rating to allowed charge current.

**Procurement candidates for qualification:** CNHL stock [330303Z (30C)](https://chinahobbyline.com/products/cnhl-3300mah-11-1v-3s-30c-lipo-battery-with-xt60-plug) or [330403Z (40C)](https://chinahobbyline.com/products/cnhl-3300mah-11-1v-3s-40c-lipo-battery-with-xt60-plug). The manufacturer's product data lists both as 3300 mAh, 11.1 V / 3S, XT60 main, JST/XH balance, 12 AWG, 5C maximum charge. The nominal 2.022 A charge is 0.61C, and 9 A/11 A output is 2.73C/3.33C. For 330303Z the listing specifies 3S1P, approximately 136 × 44 × 23 mm / 280 g. Neither listing certifies the BMS emergency voltage/timing envelope, the assembled lead order, the pack's applicable temperature limits, or installation of both required probes. Verify these before treating a purchased pack as compatible. Neither SKU has been physically qualified.

Reject 1S/2S/4S, LiHV/4.35 V, LiFePO₄, smart/proprietary balance connectors without four independent taps, swollen/damaged or mismatched packs, or packs whose only temperature sensor shares a BMS bypass path. Never open, splice or reterminate a pouch pack to make it fit. This is a compatibility specification, not permission to connect any pack to Rev A.

### Files and reproduction

- `DESIGN.md` — value calculations, margins, BOM criteria and mandatory bench gates. `SOURCES.md` — primary references and redistribution decisions.
- `checks/` — actual KiCad ERC/DRC+parity reports and calculation/invariant checks. Lack of DRC markers says nothing about thermals, battery faults, taper behaviour or protection response time.
- `tools/circuit.py`, `tools/schematic.py` and `tools/layout.py` capture connectivity, placement and power routing. The checked-in **routed** board is the deliverable; running the placement generator alone overwrites its signal routes. Use a disposable copy for regeneration.

From this directory, with KiCad 10 libraries and bindings configured:

```sh
kicad-cli sch erc --severity-all --exit-code-violations -o /tmp/battery-erc.rpt battery.kicad_sch
kicad-cli pcb drc --severity-all --schematic-parity --refill-zones --exit-code-violations -o /tmp/battery-drc.rpt battery.kicad_pcb
python3 tools/verify.py
```

First power-up is on a current-limited **three-channel, mutually isolated cell simulator** and four-quadrant pack/load emulator, not LiPo. Never use earth-referenced oscilloscope clips across the low-side protector; use isolated/differential probes. See the qualification checklist before committing fabrication or energizing physical cells.

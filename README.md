# TidyBoard

**Active engineering board: [91.7 × 98.7 mm six-layer KiCad project](hardware/size25-six/tidyboard.kicad_pro). Do not order, fabricate, assemble or energize.** Native PCB `fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a` (CAD commit `e87ac1a`). [Harness-fuse ECO and exact-revision evidence](review/harness-fuse/README.md) · [required pack-side fuse, matched holder and wiring](review/harness-fuse/HARNESS.md) · [active BOM and pick/place](review/harness-fuse/bom/) · [fitted render index](review/harness-fuse/proof/images.json). No main fuse or service hatch on board: J201.2 accepts an already harness-fused feed only. F500 and all other protection remain. This ECO saves **zero** outline area; it retires 119.22 mm² of underside placement envelope. See the [current color-coded space budget and ranked feature tradeoffs](review/space-budget/README.md). The earlier [six/eight layer comparison](review/size25-select/README.md) and its BOMs/renders are historical for `bdc0f75f`; they are not current assembly instructions.

**[Compact-first final selection: retain the 91.70 × 98.70 mm incumbent](review/compact-first/README.md).** Both smaller routed boards lower hot pack-path losses but fail loaded cable power and lose local heat-spreading/SI margin. The power ECO passes the modeled dual-host DC corner, not the physical size, process or cooling gates. [All four projects, same-load numbers, nominal/mated sizes and fitted CM5 views](review/compact-first/README.md). No higher operating rating, mixed-revision ECO or release.

**Design priority: smallest carrier that delivers the robot’s required performance.** Start every layout comparison at `hardware/size25-six` (91.7 × 98.7 mm, 9,045.413 mm² of laminate), not at one of the larger current-governor trials. Current headroom is acceptable and is not a reason to add circuitry. The 7/8 A drive/arm worksheet is a load-planning tool, not a requirement for a dedicated precision limiter. Do not enlarge the active outline, bury a connector, move the bulk into another active board, or weaken electrical, thermal or fault protection to claim a win. Compare fitted dimensions, panel use and BOM as well as the bare outline. Eight layers still require a demonstrated ≥25% footprint reduction.

**K301 decision: retain the Omron G2RL-1-E-DC12.** The smaller TE transfer relay fits but does not qualify both the hot RUN and low-current charge contacts. No screened solid-state circuit preserved the same default and isolation in less verified space. **No K301 area or outline saving was implemented.** [Selection, matched fitted views, refreshed map and reopening criteria](review/k301-selection/README.md). Keep the harness-fuse BOM above; candidate BOMs are not substitutes.

**Mobileclose verification article (not a product):** [full routed carrier](hardware/mobileclose-verify/tidyboard.kicad_pro) · [two actual acquisitions, independent AVR, numerical admission and residual](review/mobileclose-verify/README.md) · [qualification protocol](review/mobileclose-verify/QUALIFICATION.md). The guarded drive/arm and USB-priority trajectories pass the offline model; full service at the toleranced boundaries does not. [Independent Astra 6.2 extra-high review](review/mobileclose-verify/ASTRA-XHIGH.md): keep for unpowered inspection only. Fast load changes, shutdown timing, core-rail overvoltage, the first power-good interrupt and mode-strap polarity remain blockers. No authorized firmware image or hardware release. The smaller selected board is unchanged.

**Earlier [single-carrier Mobile-7A trial](hardware/pragmatic-fit/tidyboard.kicad_pro): separate host regulator and compact analog overload protection.** The two loaded USB ports and cable power pass the specified hot model, but the board cannot grant the required motor currents or enforce both service modes. [Evidence and comparative costs](review/pragmatic-fit/README.md) · [Astra 6.2 extra-high review](review/pragmatic-fit/ASTRA-XHIGH.md). **Inspection only; not the selected operating design.**

**Earlier physical Mobile-7A trial — local Kelvin, P0 FAIL.** [New isolated KiCad project](hardware/mobile7-local/tidyboard.kicad_pro) · [actual loss breakdown, full stress and verification](review/mobile7-integration/local/README.md). Local four-terminal R936 at U500 cuts the measured-on-artwork 7 A detour: modeled mated VBUS recovers from 4.190/4.145 to **4.742/4.737 V**, still <4.75 V; loaded VCONN also fails. [Independent Astra 6.2 extra-high review](review/mobile7-integration/ASTRA-XHIGH.md): inspection only. The current-sensing error budget, rail allocation enforcement and motor-fault re-arm behavior also need correction. This is not a product release. Neither control board was changed.

**First Mobile-7A integration — retained negative control; not the active board.** [Open the single routed candidate](hardware/mobile7-candidate/tidyboard.kicad_pro) · [exact baseline comparison, physical controls, hot budgets, BOM, space and fitted views](review/mobile7-integration/README.md) · [verification](review/mobile7-integration/REPLAY.md). Candidate `fa7f273d…b8bf`: 1,400 pin identities match schematic, copper and inspection films, but modeled 7 A USB-priority J530/J611 mated VBUS is only **4.190 / 4.145 V** vs ≥4.75 V. No motion, charge, fabrication, assembly or operating release. Do not mix its R918/C908, AVR, harness or assembly data with the selected fc8a07c5 PCB.

**Archived precision-limiter experiment:** [7 A continuous / 8 A brief at the 3S pack](hardware/size25-six/MOBILE-7A.md). Retain the mission calculations for sizing; do not add the trial's dedicated governors solely to enforce these numbers. Neither the lower-current trial nor the compact board has a qualified mobile operating rating.

### Prior 95 mm engineering fallback — separate, unchanged

[95 × 100 mm native KiCad project](hardware/exact95/tidyboard.kicad_pro). [Decision, blockers and reproduction](review/exact95/README.md) · [fresh inspection films and validation](review/exact95/native/) · [BOM/placement](review/exact95/bom/) · [local model views and digests](review/exact95/models/README.md). Board commit `0fd8a43`; PCB SHA-256 `02330efa21136f02870e7faeba9f40fe3d5c5bf420d3c9717f33f4469f8579d7`. [Independent Astra 6.2 extra-high review](review/exact95/ASTRA-XHIGH.md): accepted for layout selection only. Nominal seated assembly 95.000 × 100.647 × 40.431 mm; 25.0% less laminate than consolidated. Loaded VCONN still fails. Four M3 holes are **not** a demonstrated four-corner load-bearing fixture. No hardware was built or tested.

### Historical fallback (separate native and evidence; do not mix)

The consolidated 104.850 × 132.549 mm, 12,659.685 mm² [fallback KiCad project](hardware/tidyboard/tidyboard.kicad_pro), [decision](manufacturing/assembly/README.md), [checks](hardware/tidyboard/checks/consolidated/) and [model manifests](review/render-assets/consolidated/README.md) remain available at `d471702`. PCB SHA-256 `4eaa86f5acf7bbaae7441f4e3d3ff9c74b69a4cdc0847be98721392e21430aa6`.

This is a connected, 22-junction rounded profile, **not** the 95 × 100 trial or a four-corner target. It saves 6.23% router travel vs the previous public design; at lot 25 the tested 350 × 450 mm stock drops from four panels to three. [Independent Astra 6.2 extra-high review](review/render-assets/consolidated/ASTRA-XHIGH.md): accepted as a connected engineering fallback, not a radical size win or a production release. **Do not purchase for a build, fabricate, assemble or energize.** The modeled HS host has only ~4 mV VBUS margin and both loaded VCONN paths miss target. `checks/selected`, `review/selected`, `manufacturing/minsize/selected`, the [prior Astra review](review/selected/ASTRA-MINSIZE-XHIGH.md) and earlier plots/assembly coordinates are historical and must not be mixed with this board.

A compact Raspberry Pi CM5 carrier intended to power two USB-C peripherals and a 12 V serial bus servo from a protected, balance-charged 3S LiPo pack.

**[Historical independent Astra 6.2 extra-high review of the input integrated ECO](review/ASTRA-ECO-XHIGH.md): pass for engineering review; hold fabrication, purchasing, assembly and powered operation.** Both host VBUS paths calculate above 4.75 V at 1.5 A simultaneously in the specified hot DC model (J530: 4.768 V; J611: 4.755 V). Loaded VCONN falls below target, converter transient limits are unverified, and the matched CM5 sockets lack grouped-current qualification. The conditional pack budget requires ≥9.70 V at both converters and ≥85% conversion efficiency. No live battery or actuator is approved. The [earlier review](review/ASTRA-6.2-XHIGH.md) applies to the superseded CAD.

## Mobile robot power policy (active size25-six)

[Operating allocation and device-by-device gates](hardware/size25-six/ROBOT-POWER.md) · [signed-current qualification protocol](hardware/size25-six/ROBOT-QUALIFICATION.md). J800 is a **shared 2 A continuous / 3 A for ≤1 s per ≥10 s** single-load design target, not a whole-chassis output. Keep the separate 9/11 A pack path and both 1.5 A hosts. No mobile or powered release from typical duty or alternating commands.

## Working on the design

Use the [Seeed Studio KiCad MCP server](https://github.com/Seeed-Studio/kicad-mcp-server) for design inspection, edits it supports, and rule checks. The upstream Argo v2 board is **KiCad 10**, not KiCad 9. The tested environment uses KiCad CLI and `pcbnew` **10.0.8** and Seeed server revision `0b445be8668c00b0d71315e74fa2f180bca686c2`.

On the project workstation, the server is registered as `kicad`. For direct CLI work, run `. "$HOME/.local/share/seeed-kicad-mcp/env.sh"` first; otherwise the OS may launch KiCad 9. Example MCPorter commands (`mcporter` below denotes the configured client):

```sh
mcporter list kicad
mcporter call kicad.get_pcb_statistics --args '{"file_path":"/absolute/path/board.kicad_pcb"}'
mcporter call kicad.run_erc --args '{"schematic_path":"/absolute/path/board.kicad_sch"}'
mcporter call kicad.run_drc --args '{"pcb_path":"/absolute/path/board.kicad_pcb"}'
```

On another machine, install KiCad 10 including its Python bindings and libraries. Install the pinned server revision in a virtual environment that can import those bindings, register `kicad-mcp-server` as a stdio MCP server, and verify both tool discovery and a real board read. Cross-check ERC/DRC with `kicad-cli`, including unconnected items and schematic parity. A passing rule check is not a battery-safety, USB-compliance, or thermal test.

Design references: [Azlan Works Argo CM5](https://www.crowdsupply.com/azlan-works/argo-cm5) and [Waveshare Bus Servo Adapter (A)](https://www.waveshare.com/product/raspberry-pi/hats/motors-relays/bus-servo-adapter-a.htm).

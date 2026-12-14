# Jetson Orin Nano Audio + Servo · P0

**Photo reconstruction only. Not an exact clone. Do not fabricate or power.** Open `Jetson-Audio-Servo.kicad_pro` in KiCad 9 or 10. Keep the local libraries and `models/` beside the project.

- **Published:** [Teleport Connect](https://teleportconnect.com/buy/) specifies a four-layer, 77 × 79 mm L-shaped PCB, nine connectors, and the [TPA3118D2](https://www.ti.com/lit/ds/symlink/tpa3116d2.pdf), [PCM2900C](https://www.ti.com/lit/gpn/PCM2900C) and [CH343P](https://cdn-learn.adafruit.com/assets/assets/000/134/549/original/CH343DS1.PDF?1737477957). Datasheets establish chip pin functions, not board connections.
- **Estimated:** [Top](https://teleportconnect.com/images/board/top.jpg), [angle](https://teleportconnect.com/images/board/angle.jpg) and [kit](https://teleportconnect.com/images/board/as_shipped.jpg) photos guided the cutout, five holes, top placements and legends. `registration.csv` lists footprint anchors in mm from the upper-left bounding corner, not a purchasing BOM. The 0.05 mm outline stroke accounts for MCP reporting 77.05 × 79.05 mm. Thickness is a default, not a measurement.
- **Unresolved:** Backside population, gain jumper locations, hub ID, support parts, values, orientation, power and signal paths, layer stack and routing. All 42 named nets are hypotheses or individual endpoints. The schematic uses passive pin types to record the inventory; open pins are unknown, not intentional no-connects.

**Checks:** KiCad MCP created the project and checked 140 references and four layers. KiCad 9 reported zero schematic/PCB parity discrepancies. DRC found 52 missing connections and no other violations. ERC reported 320 unconnected pins and 22 dangling labels. No traces, vias or planes were invented. Matching files do not establish electrical correctness.

**For an exact match:** obtain the same revision’s native design and libraries, or all copper and artwork layers, drill files, stackup, schematic/netlist, BOM and placement data. Verify against the original assembly.

**Libraries:** `Photo.pretty` adapts KiCad Community footprints with local model paths and selected silhouette changes. KiCad 3D models and adapted library parts retain [CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/); see `licenses/`. The USB pad row and Pico, ZH, SPOX and XT30 model approximations are local. Do not use these models to certify fit.

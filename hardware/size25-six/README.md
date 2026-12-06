# Active harness-fuse ECO — engineering inspection only

Open `tidyboard.kicad_pro` here. Native PCB at `e87ac1a`: `fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a`. 91.7 × 98.7 mm, six copper layers. **Never connect an unfused pack lead.** J201.2 requires the positive feed already fused at the battery; J201.1 is insulated RAW_NEG, not system GND. [Mandatory pin-numbered external assembly](../../review/harness-fuse/HARNESS.md) · [active BOM/positions](../../review/harness-fuse/bom/) · [inspection and fit](../../review/harness-fuse/README.md). Do not order, fabricate, assemble or energize. F500 remains fitted. No board fuse or board service hatch. Local process, thermal, SI, protection and enclosure sign-offs remain open.

**K301 remains Omron G2RL-1-E-DC12, with the 82 Ω R301 and bidirectional D301.** No compact relay or MOSFET selection is fitted. [Transfer-path decision and checks](../../review/k301-selection/README.md); rejected native experiments under `review/` are not overlays for this project.

The earlier board `bdc0f75f`, its move log, BOM, films, renders and underside-fuse service analysis are historical, not manufacturing data for this project. Other feed/timing/support ledgers describe inherited unchanged geometry; none is the active electrical acceptance report.

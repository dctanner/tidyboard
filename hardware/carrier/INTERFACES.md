# Carrier integration contract (not a fabrication release)

Open `carrier.kicad_pro` in KiCad 10. The root includes PCIe, IO, CM5 Connector, and two intentionally vacant integration sheets. Replace the two integration notes with real circuits or include blocks at hierarchy root using the exact global labels below. There is no power-input header or USB receptacle in this carrier-only stage.

`CN1.73` means **KiCad footprint pad 73** on CN1. It does not mean Raspberry Pi module pin 73. The adjacent module column below follows the [CM5 datasheet §4 pinout and §2.4 USB](https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf). Full 200-pad netlist and PCB coordinates: [`cm5-pads.csv`](cm5-pads.csv). Relative to the Argo footprint, module pin = `(pad <= 50 ? 2 × pad : 201 – 2 × pad)` on CN1; add 100 on CN2. Verify orientation against physical Hirose parts on first article.

| Exact net(s), in order | Argo footprint pad(s), same order | CM5 pin(s) | Integration use |
|---|---|---|---|
| `+5V` | CN1.57/58/59/60/61/62 | 87/85/83/81/79/77 | Regulated 4.75–5.25 V at CM5; feed all six. Allow for converter transients, local bulk/ceramics, return resistance and inrush. **Never attach pack or servo power here.** |
| `GND` | all pins listed as GND in CSV | see CSV | Common reference; choose separate high-current battery/servo return paths, not a series path through CM5. |
| `+3V3` | CN1.42/.43; CN1.39 | 84/86; 78 | Pins 84/86 are **outputs** (max 300 mA/pin, 600 mA total including existing loads). Pin 78 is **GPIO_VREF input**, tied to same rail. Do not backfeed when CM5 off. |
| `GPIO14`, `GPIO15` | CN1.73/.75 | 55/51 | UART TXD0 → level-shifter TX/control, RXD0 ← translated receive. Configure correct pinmux, avoid console conflict; 3.3 V only. |
| `GPIO17` | CN1.25 | 50 | Optional separate TX-enable GPIO, not occupied here. `GPIO4` on CN1.27 (module 54) is another available option. Coordinate pin selection/polarity with servo sheet/software. |
| `USB30_D_P`, `USB30_D_N` | CN2.17/.18 | 134/136 | Host 0 USB 2.0 companion D+/D−; no polarity swap. |
| `USB30_RX_P`, `USB30_RX_N` | CN2.15/.14 | 130/128 | Host 0 SuperSpeed RX (toward CM5). |
| `USB30_TX_P`, `USB30_TX_N` | CN2.21/.20 | 142/140 | Host 0 SuperSpeed TX (away from CM5). |
| `USB31_D_P`, `USB31_D_N` | CN2.69/.68 | 163/165 | Host 1 USB 2.0 companion D+/D−; no polarity swap. |
| `USB31_RX_P`, `USB31_RX_N` | CN2.71/.72 | 159/157 | Host 1 SuperSpeed RX (toward CM5). |
| `USB31_TX_P`, `USB31_TX_N` | CN2.65/.66 | 171/169 | Host 1 SuperSpeed TX (away from CM5). CM5 TX AC capacitors are on-module; do not blindly double-cap. |
| `VBUS_EN` | CN2.95 | 111 | CM5 3.3 V active-high general USB host power permission; not VBUS itself. Each receptacle needs an appropriate Type-C source policy, current limitation, fault behavior and reverse-current protection; independently define attached cable orientation if carrying SuperSpeed. |
| `USB2_P`, `USB2_N`, `USB_OTG_ID` | CN2.98/.99/.100 | 105/103/101 | Separate OTG/flashing interface. Not the two host companion pairs. `CC1`/`CC2` (CN1.47/.48; module 94/96) are CM5 PSU sink negotiation pins, **not** CC control for either host source receptacle. |

`GPIO2`/`GPIO3` (CN1.29/.28; module 58/56) remain the shared onboard I²C bus. The CM5 provides pull-ups per its datasheet; the deleted charger pull-ups and old 3.0 V VREF source are not retained. J101=PCIe FPC, J102=fan, J103=I²C, J104=microSD (Lite only), J105=SPI. J102 pin 1 now uses regulated `+5V`, not removed `VUSB`; 2 PWM, 3 GND, 4 tacho, 5/6 shell GND. Validate selected fan startup/loading and powered-off behavior.

## Geometry and retained copper

Draft outline: 55.000 × 40.000 mm rounded rectangle (R3.5), x=122.116…177.116 mm, y=88.466…128.466 mm, four mounting-hole centers x=125.616/173.616, y=91.966/124.966. This real `Edge.Cuts` profile **is not** the EasyEDA reference contour. Upstream only provided 34 `Dwgs.User` lines/arcs with connector reliefs, not a closed routed board outline; its `Edge.Cuts` bbox described only the old connector cutouts. The historical contour stays on `Dwgs.User` for comparison. Enclosure mating clearances, battery/servo connectors, new USB receptacles and CM5 cooler access must be checked after the profile is extended for integration. PCB origin/placement of retained Argo parts and six copper layers are unchanged.

No former charger/boost/storage-cell circuits, D-PHY connectors, old USB mux/load switch/connector circuits, or their dedicated copper remain. For safety during rerouting, old shared `+5V`, `+3V3`, shared I²C traces and ground fanout serving those blocks were removed. Remaining GND planes, remote stitching vias and inner `+5V` plane were retained/refilled. Reconnect supply/return, thermal and I²C fanout; check reference continuity at every layer transition. `check_interfaces.py` confirms 510 PCIe/HDMI route primitives retain their original UUID, net, geometry, layer and width. This is not SI qualification: check impedance against the selected final six-layer stackup and the CM5 reference board; KiCad parity is not an impedance test.

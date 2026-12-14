# Jetson Orin Nano Audio + Servo Board

**P0 is an unconnected KiCad model, not a working board. Do not order, assemble or power it.** This project reconstructs the visible layout of the [Teleport Connect board](https://teleportconnect.com/buy/). It is not the manufacturer's design. The original product's ratings and wiring do not apply to P0.

## Find a connector

Look at the component side with the three USB sockets along the bottom. The reference numbers below belong to this model. Use the names printed on a commercial board to identify its ports.

![Top view: two mic and two speaker sockets on the left; power, servo and three USB sockets along the bottom](connector-map.png)

| Reference | Label | Intended use on the original product |
| --- | --- | --- |
| J1, J2 | MICS | Two electret microphones, 2-pin Molex PicoBlade |
| J3, J4 | L, R | Separate left and right speaker outputs, 2-pin JST XH. Neither speaker lead is a ground return. |
| J5 | 12V POWER | XT30 input. The original board also supplies the servo bus from this input. |
| J6 | SERVOS | 3-pin Molex SPOX for compatible **serial bus** servos, not an RC PWM header |
| J7, J8 | USB PORT 1, 2 | USB 2.0 peripherals such as a camera or touchscreen, 4-pin JST ZH |
| J9 | USB IN | Upstream connection to the Jetson, 4-pin JST ZH |
| J10 | Pads above USB IN | Alternate upstream wiring location, not an extra USB port or a part to buy |

**Don't use this map as a pinout.** Connector shape alone does not tell you how a cable is wired. The microphone polarity, gain jumpers and speaker mix circuit have not been verified on P0.

## If you own the original assembled board

Follow the supplier's instructions for that revision. On a Linux system already running the commercial board, these commands list devices without playing sound, recording audio or moving servos:

```sh
lsusb -t                          # USB hub and device tree
aplay -l                          # playback devices
arecord -l                        # capture devices
ls -l /dev/serial/by-id/          # stable serial links, if available
```

The supplier describes a USB audio device and a CH343P serial interface. If audio is missing, check both ALSA lists before changing your application's audio device. If the whole hub is missing, check that the host cable uses **USB IN**, not USB PORT 1 or 2. Serial device numbers can change; do not assume `/dev/ttyACM0` belongs to a servo controller. If the listing tools are missing on Ubuntu, the packages are `usbutils` and `alsa-utils`.

## Inspect P0 in KiCad

Open [Jetson-Audio-Servo.kicad_pro](Jetson-Audio-Servo.kicad_pro) in KiCad 9 or 10 with the adjacent libraries and `models/` folder intact. In PCB Editor, press **Alt+3** for the 3D view. Use the schematic for the component inventory and tentative signals, not for wiring.

The supplier specifies a 77 × 79 mm, four-layer board. Cutout shape, mounting holes, thickness, placements and some packages are estimates from [top](https://teleportconnect.com/images/board/top.jpg), [angled](https://teleportconnect.com/images/board/angle.jpg) and [seller](https://lectronz.com/products/jetson-audio-board) images. `registration.csv` records estimated footprint anchors measured right and down from the upper-left corner. **It is neither a BOM nor a pick-and-place file.**

## Why there is no JLCPCB order package

Run `python3 preflight.py --details` in this folder with `kicad-cli` installed. The check uses a temporary copy and returns a nonzero exit code on P0. It does not generate or upload manufacturing files.

- Of 140 references, 133 are potential fitted parts. **120 are marked TBD**, including the hub, preamp, regulator, protection devices and all resistors and capacitors.
- There are **no tracks, vias or copper zones**. KiCad reports 52 missing connections on the partial netlist. Of 42 named nets, 22 have just one endpoint.
- KiCad 9.0.8 reports 319 unconnected pins, 23 undriven inputs, 6 undriven power pins and 22 dangling labels. Zero schematic/PCB mismatches means the two incomplete files agree, not that the circuit works.

Three chips are named by the supplier. Their pin types were checked against datasheets; U4 pin 25 must remain open. These catalog matches are **research leads**, not an approved BOM or a stock check:

| Ref | Datasheet | Candidate catalog entry |
| --- | --- | --- |
| U3 | [TI TPA3118D2](https://www.ti.com/lit/ds/symlink/tpa3116d2.pdf) | [TPA3118D2DAPR · C46497](https://www.lcsc.com/product-detail/C46497.html) |
| U4 | [TI PCM2900C](https://www.ti.com/lit/gpn/PCM2900C) | [PCM2900CDBR · C180425](https://www.lcsc.com/product-detail/C180425.html) |
| U6 | [WCH CH343P](https://cdn-learn.adafruit.com/assets/assets/000/134/549/original/CH343DS1.PDF?1737477957) | [CH343P · C2846043](https://jlcpcb.com/partdetail/WCH_Jiangsu_Qin_Heng-CH343P/C2846043) |

An exact build needs the original revision's routed PCB, schematic, library parts, BOM, assembly options and stackup, or equivalent verified manufacturing data. Check all four copper layers and drills, part orientations and cable clearances. Before production, validate a first article for input protection, USB backfeed and current limits, stereo audio, mic gain, servo load, temperature and fit. See JLCPCB's [Gerber and drill requirements](https://jlcpcb.com/help/article/how-to-generate-gerber-and-drill-files-in-kicad-9) and [assembly file requirements](https://jlcpcb.com/help/article/how-to-generate-the-bom-and-centroid-file-from-kicad).

### Attribution

`Photo.pretty` adapts KiCad Community footprints with local model paths and selected silhouette changes. KiCad models and adapted library parts retain [CC BY-SA 4.0 with the KiCad exception](https://www.kicad.org/libraries/license/); see `licenses/`. The USB pad row and Pico, ZH, SPOX and XT30 model approximations are local.

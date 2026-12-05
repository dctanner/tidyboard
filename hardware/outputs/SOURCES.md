# Design sources and reuse boundary

Original TidyBoard block capture, netlists, module lands and placement. No vendor electronic design files imported. No previous TidyBoard source imported. Argo v2's connector sheet (azlan-works/Argo `c930ffd148ca183f6c6ecf282bc7807ea55420d4`) was consulted for **interface names only**. Its USB circuits are not silently duplicated here. Use the carrier's own Argo notices for that separate design.

- [CM5 datasheet](https://datasheets.raspberrypi.com/cm5/cm5-datasheet.pdf), connector pin table: 111 host enable; 134/136 and 163/165 are the D+/D− companions of the two independent hosts. Do not use CM4/OTG pins 103/105.
- [Murata OKR-T/10-W12](https://www.murata.com/-/media/webrenewal/products/power/datasheet/okr-t10-w12.ashx), MDC_OKR-T/10-W12 A09, pp. 2–4, 7. Use the finished, internally compensated module, **standard positive logic (not E)**. Land drawn from Fig. 2 and pin table.
- [TI TPS552892](https://www.ti.com/lit/ds/symlink/tps552892.pdf), SLVSH28A, §5, §7–8 and RYQ0021A example layout; [TI TPS552892EVM-111 user guide](https://www.ti.com/lit/pdf/SLVUCM1), schematic Fig 4-1 and BOM Table 4-1 (reference implementation). Freshly drawn RYQ footprint. Reference figures/PDFs not redistributed. This board and its application-specific modifications are not vendor-qualified.
- [TI TPS25810](https://www.ti.com/lit/ds/symlink/tps25810.pdf), SLVSCR1C Tables 1–2 and §8.2.1/§10.1. Integrated CC and VBUS/VCONN switches; no external Rp in parallel.
- [GCT USB4105](https://gct.co/connector/usb4105), USB 2.0 Type-C receptacle. MPN USB4105-GF-A. [ST USBLC6-2SC6](https://www.st.com/resource/en/datasheet/usblc6-2.pdf), Fig. 1, two-line USB data TVS.
- Standard board footprints from installed KiCad 10 libraries, KiCad Community, [CC BY-SA 4.0 with electronic design exception](https://www.kicad.org/libraries/license/). Only the placed instances are embedded; no stand-alone upstream library redistribution. No CAD models, PDFs or fetched autorouter binary committed. Rebuild with system-installed libraries.
- Port bulk capacitor: [Panasonic 10TPB220ML](https://industrial.panasonic.com/ww/products/pt/poscap/models/10TPB220ML), polarized 7.3 × 4.3 mm polymer tantalum, 220 µF/10 V; 40 mΩ ESR. Match the selected 7343 land against vendor solder pattern before production.

SHA-256 of consulted PDFs (for identifying revisions, not redistribution):

| Document | SHA-256 |
|---|---|
| Murata OKR | `5971f2898bf7744b50b399fd4ebfcd2957bb50ff53a2821e467f94ca50bc2f8b` |
| SLVUCM1 | `fcb1bb84a760d34aca9fb2cf8513c602a507126723bdcfaa59fa1eecc6ae7095` |
| TPS552892 data sheet | `e6c43e81cf061644829df94d5a31c01b3ed27999af6bbe71f8ea0837e32e2d92` |
| TPS25810 data sheet | `ccc31e3ad8b7970005e23ba8b6a165694f712e86fd337b9ba2fe117a98a2e13e` |
| Raspberry Pi CM5 data sheet | `47f4eada50a7e0cf4807ecb60a02774b9c151739e2d2b4df1c5315ac7ff21f92` |

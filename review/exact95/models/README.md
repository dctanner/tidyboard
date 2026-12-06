# Local fitted assembly — exact 95 mm candidate, process ECO included

**Browse `/var/tmp/tidy-exact95-02330efa-private/images/` on this workstation.** [Standard 11-image index](images.json), SHA-256 `aaa691658dda5b9d67e1bee987acf04d681859fc723b99fda854160dbe53466e`; [two additional connector details](details.json). [All 13 PNG hashes](views.sha256), register SHA-256 `2dd64993e093d96c48d0936a3d020c7cb79d99090d6d28893d13d10cdeace082`. Open `/var/tmp/tidy-exact95-02330efa-private/review-sheet.jpg` for a local contact sheet. The manifests contain names, sides, camera settings and SHA-256s of the actual labeled PNGs. Proprietary catalog/official STEP assets, composite STEP and pixels remain private, outside Git. This is not a production assembly or guaranteed fit.

| Inspect | Local filenames under `images/` |
|---|---|
| Both complete fitted faces | `top-angle.png`, `bottom-angle.png`, `top-orthographic.png`, `bottom-orthographic.png` |
| CM5R5 on bottom | `module-installed.png`, `module-lifted.png` (diagnostic +24 mm only) |
| Service / hosts / video | `service-detail-J610.png` (corrected service caption; run `python3 review/exact95/service_view.py "$W/images"` and check [digest](service-caption.sha256); `host-detail-J610.png` is the originally reviewed image), `host-detail-J611.png`, `detail-J530.png`, `detail-HDMI1.png` |
| Pack, charger, servo | `power-detail.png`, `j401-detail.png`, `j800-detail.png` |

All 248 fitted occurrences (172 top / 76 bottom, including MODULE1), 1,057/1,057 geometric pad/hole witnesses, 35 role/polarity witnesses, independent native STEP import. 218 KiCad library, 21 catalog, eight drawing-based and one official manufacturer CM5; **not 248 manufacturer models**. Both CM5 socket registrations within 0.013 mm; R5 at 4 mm nominal mate. Only intended socket/module intersections exceeded threshold ([results](interference.json)); never infer contact wipe or insertion force from that. The full views show the CM5 on one face and service/power fittings on the other. Nothing tests the real chassis, heatsink, fuse service or screw torques; an open J101 latch and J401/C102 grip remain critical.

- Native electrical PCB SHA `02330efa21136f02870e7faeba9f40fe3d5c5bf420d3c9717f33f4469f8579d7`. Realistic render-only native overlay `fad7971b77cef7b0202f9242bc8960ee8501a09d17a144f81c4594039430aea7`; not a routing file. Actual local composite at `/var/tmp/tidy-exact95-02330efa-private/native-all.step`, SHA `11050ea1a7d6dd4679f5441d61c72d0da5695f18c998e1e6881769342c3805e3`.
- Reproduce from `publish/` with pinned libraries, private hash-pinned model cache, KiCad 10.0.8 and isolated build123d. Use a **new directory outside the checkout** (`$W` below). `FETCH=0` is deliberate. Repeat runs may have timestamped STEP exports; validate poses/land witnesses, not visual resemblance.

```sh
B=hardware/exact95/tidyboard.kicad_pcb
W=/var/tmp/tidy-exact95-independent-render  # must not exist
FETCH=0 bash review/render-assets/run.sh "$B" review/exact95/bom/bom-per-ref.csv \
  /var/tmp/fit-close/cm5vendor/CM5R5-3dsteps.step "$W" /var/tmp/model-coverage/cache \
  'Exact 95 final | inspection only | DO NOT BUILD'
# To reproduce the two additional views in the ORIGINAL registered directory:
. "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TB_KI
python3 review/exact95/extra_views.py /var/tmp/tidy-exact95-02330efa-private
```

For the registered set, `python3 review/exact95/audit95.py --images /var/tmp/tidy-exact95-02330efa-private/images` checks the actual PNG bytes. No upload permission or release signoff is implied.

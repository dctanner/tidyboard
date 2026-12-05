# Visual review — NOT_READY

All five PNGs are native KiCad CLI **10.0.8** ray traces of the saved, filled `hardware/tidyboard/tidyboard.kicad_pcb` at **1867900ad91dcfc1979de2b70c0d8a8fed9cc838** (SHA-256 `345951ad266a34d98fb2f47025e084010374b8cc6c74cb5d56af69b482245da9`). Images were not synthesized from pad positions or populated with proxy boxes. `render.sh` reproduces the views; `images.sha256` pins the delivered images. No fabrication, purchasing or enclosure sign-off.

| View | Purpose |
|---|---|
| [Top](top.png) / [bottom](bottom.png) | Overall perimeter, assembly density, visible routing and protected power sections |
| [Angled](angled.png) | Relative height of installed library models; missing parts do **not** imply physical clearance |
| [Upper connector detail](connectors.png) | J530 and carrier/USB overlay from top; inspect exposed lands where models are absent |
| [Socket detail](sockets.png) | Underside CM5/FPC land patterns. A mechanical drawing is still needed for their mating Z. |

**Model coverage:** `models.csv` resolves 197 of 274 footprint instances to actual KiCad library files. 46 point to unavailable files; 31 have no declaration (includes test points and holes). The original EasyEDA STEP payload is not in the upstream tree. J530, JST pack headers, fuseholder, several inductors, capacitors and power packages have installed models. J610/J611, HDMI1, J101–J105, both DF40s, the installed CM5/cooler, XT60PW-M, K301 and U500 are among the unresolved/absent bodies. No vertical XT60 or unrelated HDMI shell substituted. Missing vendor font falls back to Noto Sans. This is a partial but actual CAD population, not a completed assembly model.

**Access screen:** [`access.json`](access.json) reports zero 2-D objections for J530 (top edge), J610 (left), J611 (right), J201 (pack wing). [`ports.json`](ports.json) records actual rotated shell datums, not footprint-anchor estimates; dimensions of the two EasyEDA front lines still need manufacturer's drawing confirmation. Checks use 16×35 mm USB and 24×45 mm pack plug sweeps plus 3 mm each side for grip. No case, screw fixtures, installed module, cooler or cable-bend/boot model was assumed. Confirm HDMI→adjacent USB simultaneous grip, card insertion and FPC latch/fold with module mounted, real cable Z and pack strain relief in the enclosure before claiming serviceability.

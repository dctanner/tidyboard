# Previous public board — historical native views

The following text and images were frozen for `d60feaa`, not the current file at the project path. For the active board see the [consolidated fitted-view manifest](../render-assets/consolidated/README.md).

Exact board: [`b4ef9cf`, PCB SHA-256 `a53401dc7193c1fb103e620e53b6b2040219e52ac3be5b12faed414d2c9b2e76`](../../hardware/tidyboard/tidyboard.kicad_pcb). The [whole-board decision, numerical clearance and access evidence](../../manufacturing/minsize/selected/README.md) controls. These are KiCad 10 renders, not enclosure photos, vendor solids for every part, or proof of thermal or plug fit. Fitted model availability varies; light-gray abstract boxes include dimensional proxies. The CM5 envelope (bottom) is 4 mm above its mounting face. Do not confuse the two exposed white connector bodies in the module-removed view with an alternate board.

| Assembled views | Detail |
|---|---|
| [![Top](top.png)](top.png) | [![Bottom with CM5](bottom.png)](bottom.png) |
| [![Angled native assembly](angled.png)](angled.png) | [![Underside with only the module model removed](module-removed.png)](module-removed.png) |
| [![Carrier ports and legends](connectors.png)](connectors.png) | [![Power connector, fuse and balance region](pack-connectors.png)](pack-connectors.png) |

Top left: original Argo HDMI/service/host/PCIe region; right: folded balance/probe connectors above the BMS. South: external pack outlet and relay/fuse; opposite side: converter/guard near the lower left. [Native pad/label map](../../hardware/tidyboard/checks/selected/assembly-pin-map.csv). `images.sha256` binds these six files; `native.sha256` binds their input. Regenerate with `bash review/selected/render.sh` using KiCad 10.0.8 and its matched native STEP importer. No mounted case, heatsink or cable geometry is implied. Images in the parent review directory and its `keyed`/`eco` subdirectories are **historical**, not current assembly guidance.

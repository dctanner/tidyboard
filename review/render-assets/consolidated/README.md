# Fitted views • consolidated `4eaa86f5` • private inspection

[Active native](../../../hardware/tidyboard/tidyboard.kicad_pcb) · [current reconciled BOM](../../../hardware/tidyboard/checks/consolidated/bom/bom-per-ref.csv) · [source, cameras and PNG digests](images.json) · [per-reference register](per-ref.csv) · [assembly/access measurements](../../../hardware/tidyboard/checks/consolidated/installed.json).

The unchanged `d60feaa` overlay, polarity, seating, native STEP and ray-trace pipeline ran offline against PCB `4eaa86f5acf7bbaae7441f4e3d3ff9c74b69a4cdc0847be98721392e21430aa6` and freshly reconciled BOM `e4cf8dac07f0771674264fea4daa0f3d274a023da99f7ac83dcf7901073277cc`. **248/248** native occurrences resolved (130 top, 118 bottom): 247 fitted BOM references and seated MODULE1. This includes the actual 1,076-solid CM5R5, not a rectangular proxy. The overlay changes only model clauses; the active PCB is not the render overlay. [Coverage/exclusions](coverage.json) · [native occurrence positions/heights](native-occurrences.csv) · [1,057 projected terminal/hole witnesses](surface-proof.json) · [35 pin roles](polarity.csv). [Closed-solid pair check](../../../hardware/tidyboard/checks/consolidated/interference.json): nonzero intersections occurred only within the two registered CM5 mating interfaces. Socket spring contacts are illustrative; open surfaces, contact deflection and tolerances are not modeled. These measurements do not establish connector force, solder, fabrication, launch SI or heat performance. See [asset provenance and approximations](../README.md): 21 catalog, 218 library, 8 original detailed drawing, 1 manufacturer. Open/degenerated shell limitations apply. No cooler, cable, separate fuse blade, or enclosure falsely presented as verified.

**Private rendering workstation only:** [all twelve views](file:///var/tmp/tidyboard-assembly-4eaa86f5-private/images/) · [top](file:///var/tmp/tidyboard-assembly-4eaa86f5-private/images/top-orthographic.png) · [underside](file:///var/tmp/tidyboard-assembly-4eaa86f5-private/images/bottom-orthographic.png) · [front angle](file:///var/tmp/tidyboard-assembly-4eaa86f5-private/images/top-angle.png) · [rear angle](file:///var/tmp/tidyboard-assembly-4eaa86f5-private/images/bottom-angle.png) · [installed CM5](file:///var/tmp/tidyboard-assembly-4eaa86f5-private/images/module-installed.png) · [lifted diagnostic](file:///var/tmp/tidyboard-assembly-4eaa86f5-private/images/module-lifted.png). Also J610/J611, J201/K301, J401/J800 close-ups. Use the filenames in `images.json` under `/var/tmp/tidyboard-assembly-4eaa86f5-private/images/` if your viewer disallows `file:` links. The private project with **all** 248 bodies is `.../assembled.kicad_pcb` in the parent of `images/` on that same host. Do not move it without re-resolving the hashes/asset paths. Native housing and surface registration rather than exact markings or colors is the goal. The manufacturer solid, catalog models, assemblies, tessellations and PNGs are not redistributed. Do not use the lifted view to design a case.

To regenerate locally, from the root:

```sh
H=hardware/tidyboard
E=$H/checks/consolidated
# Reconcile rather than using a previous board's BOM, even if its checksum matches.
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
python3 manufacturing/final/reconcile.py --board "$H/tidyboard.kicad_pcb" --sch "$H/tidyboard.kicad_sch" --out "$NEW_PRIVATE_BOM"
bash review/render-assets/run.sh "$H/tidyboard.kicad_pcb" "$NEW_PRIVATE_BOM/bom-per-ref.csv" "$OFFICIAL_CM5_STEP" "$NEW_PRIVATE_OUTPUT" "$PINNED_PRIVATE_MODEL_CACHE" 'CONSOLIDATED / 4eaa86f5 / INSPECTION ONLY'
python3 review/render-assets/test_manifest.py --proof review/render-assets/consolidated --board "$H/tidyboard.kicad_pcb" --bom "$E/bom/bom-per-ref.csv" --label 'CONSOLIDATED / 4eaa86f5 / INSPECTION ONLY' --images /var/tmp/tidyboard-assembly-4eaa86f5-private/images
```

PNG digests attest the captured bytes, not cross-GPU bit-for-bit repeatability. `review/render-assets/baseline` remains the previous public-layout register and the default historical manifest test still checks it independently.

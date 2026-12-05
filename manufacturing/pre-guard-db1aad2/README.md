# Pre-guard composition: db1aad2, dry-run only

**HOLD. This snapshot predates the additional protection and the downstream layout/closure pass. It is neither current-release evidence nor a JLC ordering file.** The committed `hardware/tidyboard` from `db1aad2ea63a7885c1dc127433eae580ca44681a` was extracted without edits; source scopes are those of `02f4280`. Do not apply this parts list, origin, counts or connector offsets to a changed board without regeneration.

| Native 10.0.8 test | Result |
|---|---|
| KiCad XML to source symbol crosswalk | [201 matched](final-map-review.csv) including 18 non-purchase lands; 5 board-only mechanical footprints are outside the XML, not unresolved electrical symbols. 3 intentional reference changes: battery J101 → **J401**; servo12 C530/C531 → **C630/C631**. usbhosts C530/C531 remain C530/C531. No duplicate final targets. |
| PCB population vs native position CSV | 206 footprints, 183 fitted, 176 top/7 bottom, 183 native position rows; no duplicate or missing fit refs. [Final positions](final-placements-review.csv) include non-machine placements; do not export this table as CPL. |
| Procurement | [183 individually mapped fit refs](final-purchase-review.csv); [110 groups](final-groups.csv) by code/footprint. Includes one unresolved catalog match (Coilcraft L510), ten zero-stock fit refs and four individually documented Standard-only refs. Candidate electrical/footprint changes, stock sufficiency and actual supplier rotations require signoff. |
| Actual outline / etch | One rectangular outline, no internal cutout, bounds x=40…200 mm, y=8…119 mm: **160×111 mm**, 6 Cu layers, 1.6 mm. With rails size needs rechecking. Minimum outer width **0.109 mm**; 813 outer segments under 0.15 mm, incompatible with cited 2 oz process floor. See [boards.csv](boards.csv). |
| Independent native ERC | `sch erc --format json --exit-code-violations`: exit 5. 3 errors (power pins undriven on IO, servo12, servo), 48 warnings. |
| Independent native DRC | `pcb drc --schematic-parity --format json --exit-code-violations`: exit 5. **893** rule findings (738 errors/155 warnings, including 499 clearance, 199 track width), **259 unconnected**, zero schematic-parity findings. Zero BOM discrepancies is not copper closure! |

## Mechanical implication of the actual global placement

* Both USB-C footprints face −Y: J530=(79,38), J540=(55,38), 180°. Their projected AABBs start at y=33.795: **25.795 mm recessed** from the top edge on the mating axis, not a 0.205 mm overhang of the global outline. The 0.205 mm overhang in the standalone is relative to the obsolete *local* block boundary. No cutout is present. No other top-side placed body is visible in the straight socket-width strip closer to that edge, but the PCB itself is there. Demonstrate mated plug thickness, overmold, shell clearance and panel reach, or move/notch the outline and reroute/validate shielding and impedance.
* Horizontal XT60 J201's bbox begins y=38.125: **30.125 mm recessed** from the upper edge. Its straight approach footprint-width strip overlaps the x-range of C510 (polarized 8 mm dia × 10.2 mm tall, y=18.725…29.560) and R500 in plan. This is an access conflict to inspect at real connector/mate Z height, not proof from a bounding box that a particular plug will collide. Strain relieve the 14-AWG lead and provide space for disconnect without levering the PCB. Review mated/service volume of J401, J301, J800, fuse removal and CM5/heatsink/FPC/SD access as well.
* HDMI1 AABB overhang 1.2065 mm, SW3 0.105 mm and board-only MODULE1 0.335 mm; face/rail and underside clearance need an actual 3D fixture study. C526 vendor body is 1.9 mm taller than the nominal native model. See [the full DFM and parts evidence](../README.md).

## Repeat at the real integration revision

```sh
. "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export KICAD_CLI=/var/tmp/tidyboard-argo-k10/cli
python3 manufacturing/audit.py --final hardware/tidyboard/tidyboard --out manufacturing/.work/current
# If the protection and other newly introduced stages have their own native project:
# add --scope uniqueName=hardware/path/to/projectStem, then reconcile/select its parts and re-run.
# If UUIDs changed, add a reviewed --refmap table (scope,ref,final_ref), not closest-ref matches.
```

To reproduce this provisional snapshot rather than the current board, extract `git archive db1aad2 hardware vendor` into `manufacturing/.work/pre-guard/` and substitute `--final manufacturing/.work/pre-guard/hardware/tidyboard/tidyboard`. Symbol UUIDs reused across C530/C531 are accepted only with unambiguous value/footprint signatures. Duplicate source/destination, unknown mappings, changed/excluded electrical parts or new unmatched parts fail closed; a changed value/land does not inherit a supplier ID. Check command exit status before using any output, even for review. Per-ref identity mapping can pass with incomplete **procurement** or **DRC**; neither is waived.

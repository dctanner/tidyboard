# Conditional 8L review — engineering inspection only, not order data

**Reference: `d82bc9a`, `hardware/exact95/tidyboard.kicad_pcb`, SHA `02330efa21136f02870e7faeba9f40fe3d5c5bf420d3c9717f33f4469f8579d7`.** `hardware/tidyboard` is *not* the reference board. Original designs, cached model locks/assets, rights and limits stay as in [exact95](../../review/exact95/README.md). Nothing here allows manufacturing, energizing, claiming a power rating, or transferring private CAD.

## Exactly which stack?

Use **JLC08161H-3313**, not generic 8-layer, “No requirement”, another 3313 variant, or guessed 17.5 µm inner foil. Nominal 1.60 mm ordinary FR-4 multilayer; mechanical through drills only. [Enabled row](JLC08161H-3313.json), supplier code `202604290503317156`; 1 oz external, ½ oz internal. Both faces .035 mm and all six inners .0152 mm in supplier table. Unlike the 6L reference, **three cores**. Top to bottom dielectric *copper-to-copper*, matching compressed material table:

| Gap | dielectric material | pressed mm | nominal model Dk |
|---|---|---:|---:|
| L1–2 and L7–8 | 3313×1 prepreg | .09940 | 4.10 |
| L2–3 and L6–7 | FR-4 core | .10000 | 4.60 |
| L3–4 and L5–6 | 2116×1 + 2116×1 + 2116×1 | .11640+.12400+.11640 = .35680 | 4.16 |
| L4–5 | FR-4 core | .30000 | 4.60 |

**Dk provenance:** [JLC’s official impedance page](https://jlcpcb.com/impedance), *Controlled Impedance PCB Parameters and Stackup*, §1 gives 3313=4.1 and 2116=4.16; §3 explicitly lists “Core dielectric constant” **4.6**. These are supplier-published nominal design-model values, not lot measurements. [Single, parsed writer handoff with individual plies, Dk and both raw hashes](JLC08161H-3313-parsed.json). Offline rebuild: `python3 manufacturing/size25/stack_record.py RAW_8_LAYER_CATALOGUE.json SAVED_IMPEDANCE_PAGE.html`.

Sum Cu + dielectric 1.5736 mm; cured mask and finished-board tolerances distinct. Do not change core to force the sum to 1.600 or assert measured Dk/loss. KiCad tag `(property "FabStack" "JLC08161H-3313")` **or** include supplier name in an actual matching stack material (not just free text); expected PP layer material `3313`/`2116`, core `FR4`, `dielectric_constraints yes`, 1.6 nominal carrier, exact table weights and physical sequence. KiCad's gbrjob must also contain measured stack *declarations*, all 8 films and through drill spans. Preserve F/B mask/legend/paste stack entries so it actually exports thicknesses. [Comparable named six row](JLC06161H-3313.json): .0994/.550/.1088/.550/.0994; Cu .035/.0152/.0152/.0152/.0152/.035. Use same surface finish and green mask for commercial comparisons (propose ENIG; reference native `copper_finish None` means unspecified, **not confirmed ENIG**).

**Primary sources accessed 2026-12-06 UTC**, no design geometry/attachments submitted. [Public stack overview](https://jlcpcb.com/impedance) SSR HTML SHA `bcaa89a08f9528a689184f61ff7e29ac8f6a7f29648a1fec115086020962f141` only includes 4/6 rows by default. Its JS selects templates using [JLC public catalogue endpoint](https://jlcpcb.com/api/overseas-core-platform/shoppingCart/getImpedanceTemplateSettings); this is a read-only table lookup, not a quote/order action. Re-fetch or inspect locally:

```sh
for n in 6 8; do curl --fail-with-body -sS -H 'Content-Type: application/json' \
  -d "{\"stencilLayer\":$n,\"stencilPly\":1.6,\"cuprumThickness\":1,\"insideCuprumThickness\":0.5}" \
  https://jlcpcb.com/api/overseas-core-platform/shoppingCart/getImpedanceTemplateSettings > /var/tmp/jlc-size25-table-$n.json; done
# select .data[] where .showName is exactly JLC0{n}161H-3313 and .enableFlag, parse the JSON strings in .iaminationList[].content
```

Full responses SHA 6 `e08ff0a5b858faaf621489f8f96340ffa0c259303dec0193d446715d8d787cb9`, 8 `4c0550442b46070e8386fef0e249cde01cdd5ce97329e881d6780230166dbafd`; selected row JSON committed. [JLC capabilities](https://jlcpcb.com/capabilities/pcb-capabilities) SHA `d68aa7fdc32f6b5be0f8641aa1fe06e49b31aed1d24829eccdb18029dafced70`: ±10% controlled impedance (not link compliance); green mask Dk 3.8, 3313 4.1, 2116 4.16. Supplier published **multilayer .09/.09 mm** minimum trace/gap, avoid BGA-only 3 mil exceptions; do **not** lower native rules or convert donor escape exceptions to board-global settings. Prefer ≥.10/.10 and project-specific larger minima; use .20 mm drill and ≥.45 mm land where possible. Supplier calls out .15 mm drills and .20/.25 drills with land <.45 as extra-charge; no .10 mm microvias at 1.6 mm. Through drilled/capped **not** blind/buried/laser/backdrill. Published epoxy/copper-paste fill+cap range .15–.55; confirm actual average vs required minimum plating, slots, cap flatness and planarisation, open connector tabs, solderable thermal PTHs and count of all genuine overlap sites. Average bore plating **18 µm** is not a guaranteed ≥20 µm minimum. Hot models must bracket it; do not credit conductive fill. Nominal PTH bore +.13/−.08, position ±.075; inspect actual drawing tolerances and .2 mm route edge capability vs tighter native edge rule. `process_cam.py` uses stricter role-specific hole/land screens, not silent marketing-minimum waivers. Confirm any exceptional slots with fab before use.

## Routing, spread, and coupon qualification

L2/L7 are the preferred uninterrupted local return surfaces for outer links. Mixed-power layers are not guaranteed GND merely because an image exists; no reference beyond an intervening conductor. L3/L6 need actual intact near .1 core reference and far .3568 prepreg plane in the 2-D screen; L4/L5 *must not* reuse that geometry. Eight layers allow separately guarded +12V, pack, returns or extra signal deck; neither routing capacity nor current sharing follows from adding plane names. Explicitly map every SS/HS/HDMI/PCIe section, both USB reversals, powered vs GND planes, anti-pads, paired signal+ground transitions, via stub and launch. [Measured rule seed FEM](evidence/sections8.csv), geometry in **width / edge gap**, symmetric side clearance .5 mm, not blanket rules:

| Candidate cross-section | W / S mm | fine nominal Zdiff | coarser two adverse corners | disposition |
|---|---:|---:|---:|---|
| L1/8 USB incl service or CM5 PCIe | .138/.156 | 90.09 Ω | 82.31–97.78 Ω | coupon, not bus signoff |
| L1/8 HDMI | .109/.152 | 98.16 Ω | 89.25–107.00 Ω | low corner outside 90–110 |
| L3/6 USB if both planes as modeled | .120/.215 | 90.41 Ω | 81.92–99.00 Ω | little residual margin |
| L3/6 wide HDMI **coupon only** | .109/.500 | 100.25 Ω | 90.77–109.94 Ω | wide weak coupling, not route recommendation |
| Donor-like L3/6 USB width | .123/.152 | 85.02 Ω | 76.75–93.32 Ω | cannot transfer six-layer rules |
| Legacy long host L1/8, side .20 | .160/.165 | 84.77 Ω | 77.65–91.78 Ω | known adverse corner; no blanket pass |

`field8.py` uses inherited 2D odd-mode electrostatic FEM, 2.5/5 µm meshes, ±15 µm finished etch bias, fixed pitch, ±5% dielectric and ±3% Dk; trapezoid + nominal mask; these are sensitivities, not contracted tolerances or via/eye simulation. Native copper thickness traversal and `paths.py` use actual layer depths. `register.json` gives nearest signal-transition-to-GND-via distance and actual projected GND / +5V lengths on **each immediate neighbor** by net and width. Always check which plane, its continuity/current return and transition stitching, not just aggregate percentages. Barrel thickness/roughness/Dk, loss, skew/sloped copper and EMI remain holds.

Use [existing coupon/qualification traveler](../si/TRAVELER.md) with updated layer spans, geometry, board/panel/site ID and reference sheet. 100 mm uniform strips/representative spread glass in both panel axes, opposite sites, each used face/interior class; de-embed paired 2×thru/GSSG launches; include separate coupons matching signal+return-via/filled launch/antipad/depth/stub vs straight lines, ±10% every resolved differential point incl uncertainty. Supplier microsection/actual foil, etch bias, dielectric and launch/return characterization + through continuity test; require re-review of artwork changes, not swap “equivalent” coupon. The 12 mm band is a **comparison reservation only**; several dual-orientation/launch coupons may need a second rail, larger panel or sacrificial unit. Price/yield depends on this; ask written plan, do not assume one 12 mm strip qualifies 8 layers.

Initial foil sum 6L .1308 vs 8L .1612 mm, so a board exactly at 75% area starts with only **92.43%** of baseline total foil volume before patterning (75% external foil area); extra layers do not automatically preserve heat spreading. Require local *connected* copper near each U500/U510/Q900/charger/protection/shunt/relay, heat into actual package tabs, via walls & airflow. Compare both supply and return in actual full-board loaded network with barrel depths and mesh sensitivity; check shared-return assistance separately, never allow CM5, VBUS, VCONN, motor, charge or fan derating to buy area. `power.sh` exports only the named nets/terminal sheets, but on **all** enabled layers, from saved copper (matching X2 separately checked); physical terminal and through-barrel conductances, ROI from native edges, 18/20 µm sensitivity. No model of contact, MOSFET or converter **thermal** dissipation, switch transients/regen, cell temperature, actual molded harness or enclosure. Do not energize on these results.

## Gates and repeatable use

Native x/y KiCad single exterior loop polygon, no slots/cutouts counted as shrink; reject malformed or disjoint outline. As on exact95 (unrounded 9494.622714305819 mm²), use KiCad polygonization for dielectric and centreline extents for bbox, **not line-width-added .gbrjob size**. Compare without rounding: **bbox ≤7125 AND dielectric ≤7120.967 mm²** for 8L; .75×9494.622714305819 = 7120.967035729…; explicit user limit is tighter. Round-rectangle mathematical area differs by microns of chordization; our CAM separately registers *every* native segment/arc endpoint+arc midpoint, checks single closed loops and physical containment, reports independent finely chordized area. For knife-edge decisions additionally require the true analytic Gerber arc integral below the threshold; the gate computes it from directed line/arc edges (also checks exact cardinal extrema for bbox), preventing chordization from converting an over-limit physical shape into an accepted one. Real module/connector projections and 3D service/screw access separately mandatory. A footprint, lost zone or trimmed connector volume is not a win.

From root on a candidate branch fetch **local only** `git fetch /path/to/fab size25/fab`; cherry-pick the `size25/fab` commits after `d82bc9a` in order or bring in `git checkout FETCH_HEAD -- manufacturing/size25/` **only if this does not overwrite your own unrelated files**. No board modified by the tools. Preserve all project-relative sibling symbols & footprint library dirs; copying only `.kicad_pcb` loses ERC/DRC evidence. Baseline project rule/exclusion or ERC changes trigger a manual review, not a waived check. Source footprints are checked by DRC and render lock; all positions/installed stack still need real mechanical proof.

```sh
B=hardware/exact95/tidyboard.kicad_pcb       # or candidate's co-located native project
W=/var/tmp/size25-my-candidate-new           # MUST NOT EXIST, on disk
bash manufacturing/size25/gate.sh "$B" "$W"
# Additional real 247 fitted BOM occurrences + actual seated CM5, all guarded by NEW fresh gate:
FETCH=0 bash manufacturing/size25/run.sh "$B" review/exact95/bom/bom-per-ref.csv \
 /var/tmp/fit-close/cm5vendor/CM5R5-3dsteps.step "${W}-model" /var/tmp/model-coverage/cache \
 'Candidate, exact revision | inspection only | DO NOT BUILD'
# Unpowered DC copper screens; no hardware rating, no substitution for bench or thermal test:
FEM_PYTHON=/path/to/isolated/numpy-scipy-shapely-triangle/bin/python \
 bash manufacturing/size25/power.sh "$B" "$W/gate.json" "${W}-power18"
# Join ONLY matched-revision evidence; refuses weak host margin regression vs exact95, not a release:
python3 manufacturing/size25/compare_revision.py "$B" "$W" "${W}-model" "${W}-power18"
# Repeat with FEM_BARREL_MM=.020 (historic barrel assumption); inspect mesh residuals, ALL four flips,
# input/regulated legs & shared ground, CM5 per-terminal currents, separate run/pulse/charge. No averaged signoff.
```

`python3 -B manufacturing/size25/check_evidence.py` tests the committed matched snapshots; `--release` must refuse. `gate.sh` refuses stale dirs, runs native saved+refill DRC w/ SCH parity and identical ERC warning identities, regenerates Gerbers and separate PTH/NPTH Excellon, registers native centerlines/zones, actual stack/job/X2 identity/plating/profile+slot endpoints at source coordinates, 1056 named XML/native identities, then reconstructs physical islands independently from *all 6 or all 8 copper images*, subtracting holes and joining only plated walls. Label after physical union, test even **padless but named** tracks/planes; ≥1 mm routed or ≥5 mm² filled native/film copper each layer (token filter, not proof of good routing). POFV/mask/paste, local references/lengths, fit and panel reports. `gate.json` exists with data only at completion; CI should check process exit. Smaller footprint does not waive any SI/hot/mechanical/assembly requirements. Legacy exact95 verifier/source hashes untouched. Updated KiCad pipeline and Gerbonara/Shapely are mandatory, avoid Python `-O`. Register refusal for unsupported geometry is a hold, not permission to skip.

Model runner checks underlying materials, lands, 248 actually fitted occurrences (not 248 supplier models), mated CN1/CN2, locked cache and official CM5, native STEP back-read, contacts and polarity, solid intersections, installed XYZ and service. Every board gets new coverage/CAM, then per-ref conservative physically installed STEP bbox outside actual profile vs exact95 and actual panel placement witnesses. Greater external overhang cannot reduce apparent size; a conservative bbox false-positive needs exact projected BRep review. Existing fit scripts refuse unbounded body/peg or unsupported flipped CM5 cases (do not equate refusal to physical impossibility). No physical screw-load, housing, bend, J101 latch or hot package approval from CAD. Keep proprietary STEP/PNG private; repo only scalar evidence; [provenance/rights](../../review/render-assets/README.md). Connected renders and `native-proof.json` alone are not qualification.

Smoke tests on tiny **non-product, non-candidate** 8-layer serial through-via fixture with NPTH slot; do not order. Uses named 1.6 mm product stack but not product placement/BOM or pin count. Every layer required for end-to-end continuity. Tests preserve headers on damaged films and explicitly corrupt interior g6, a valid closed profile and/or a same-center rotated slot. Real fresh six product gate is the positive control for 322 islands. No eight-layer product pass is implied. Run:

```sh
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="${PYTHONPATH:-}:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages:$PWD/hardware/tidyboard/tools"
python3 manufacturing/size25/smoke.py /var/tmp/new-size25-nonproduct-smoke
python3 manufacturing/size25/power/smoke_barrels.py export /var/tmp/new-size25-nonproduct-smoke
env -u PYTHONPATH -u LD_LIBRARY_PATH "$FEM_PYTHON" manufacturing/size25/power/smoke_barrels.py solve /var/tmp/new-size25-nonproduct-smoke
```

The independent DC smoke on its real eight-sheet geometry (terminal planes 0 and 7) yields ~99.3 mΩ nominal; deleting **either L6 or L7** in the mesh input opens the chain. This is a test fixture, not measured or an 8L product load rating.

Optional FEM solver scripts in `power/` derive from pinned, read-only local engineering tools of `34a1e9a8628b8441c20de97f04633639e7ac7b6b` (`hardware/tidyboard/tools/{host_copper,host_fem}.py`, `exploration/relief/{joined_power,shared_ground}.py`); adapted here for exact registered stack, every layer, no donor crop, hot no-assistance host mode, explicit barrel sensitivity, full KCL and conservative sharing. All candidate board input **only** from the nominated PCB; no donor board or model result substituted. [Matched cost/disposition](COMPARISON.md).

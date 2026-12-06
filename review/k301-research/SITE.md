# Site, copper pocket, pinout and profile

**What was measured.** [`site.py`](site.py) loads KiCad native copper (`fc8a07…c081a`), `6556828`'s registered fitted-site polygons and actual poses. [Control rows](../space-budget/current/parts.csv): union(courtyard, fitted XY body box clipped to board) K301 380.4771 mm²; D301 24.3951, R301 20.0025 mm². No intersection, top transfer union **424.8747 mm²**, *not* the bounding rectangle around three separated parts. Q301 is outside this budget and stays. Below is an **independent drawing projection**, not a claim that these particular lands/routes have been implemented.

| Same metric | Omron control | TE 1393280-6 projection |
|---|---:|---:|
| body maximum L × W × H (mm) | 29 × 12.7 × 15.7 | 13.2 × 12.2 × 10.1 |
| relay site incl courtyard / maximum body (mm²) | 380.4771 | 173.9900 = 12.7 × 13.7 (max TE body +0.25 mm/edge planning courtyard; not vendor-mandated assembly clearance) |
| union **with** retained top ballast + TVS (mm²) | 424.8747 | 218.3876 |
| gross net local placement difference (mm²) | — | 206.4871, 48.6% of transfer union; excludes no safety part |
| installed board perimeter change / laminate saving | — | **0 mm / 0 mm²** |

At (159,167.5) with long side N/S, old K301 bounds `(152.505,159.805)..(165.495,189.095)` and projected new site `(152.65,160.65)..(165.35,174.35)`. R301 `(153.575,141.09)..(159.925,144.24)`, D301 `(153.255,145.505)..(160.245,148.995)` unchanged. [Machine receipt](site-projection.json). Hongfa HFK7 max body + same planning clearance = 15.0 ×10.2 = 153.0 mm²; supports retained total 197.398, gross delta 227.477; smaller at cost of unresolved NC continuous qualification. HFK9: 18.6 ×13.8 = 256.68, +44.398 = 301.078, delta 123.797; taller. Neither hypothetical is a verified placement. Lead/tin, standoff, PTH assembly/rework, solder heels and 3D tolerance remain. TE's 5.6 mm lower maximum local body does **not** make the entire product 5.6 mm thinner.

**Not all this XY is usable.** Exclude other top fitted sites, then subtract saved top tracks (inc. via flashes), pads, conservative through-shaft AABBs and a further 0.25 mm radial screen. Existing old relay pads and tracks are intentionally *not deleted* in the control-copper screen. Residual fragments **150.6309 mm²**; largest fully contained axis-aligned 0.25-mm-grid rectangle **12.5 × 3.25 mm = 40.625 mm²**, x=152.75..165.25 y=174.75..178.0. Excludes saved pours only in that first case: potentially useful **after** a refilled and validated GND change, not a new footprint entitlement. If *every* saved F.Cu area incl ground pours and rule areas is reserved with 0.25 mm buffer, **zero** qualifying area on this unmodified control. SMD insulated body above untouched, masked copper may be possible, exposed lands are not interchangeable with a body shadow. Neither rectangle presumes free inner escape/return or bottom rework space. New PTH approach, power fanout and guard reroutes can consume more. Do not add a second site's savings to this. Recompute on candidate with `--board` for actual routed dimensions/copper. No independent candidate CAM implied by a projection.

**Why no outline saving.** Actual Edge.Cuts bbox `x=96.9..188.6, y=100..198.7` (91.7 × 98.7 mm); rounded corners, native/tessellated 9045.413 vs CAM exact-arc integral 9045.425 mm². Old relay was already ≥9.605 mm inside the south bound (and ≥23.105 mm from east). J201 and HDMI1 occupy south y=198.7, J530 east x=188.6, J611 north y=100, J610 west x=96.9. Ports/mating clearances, inner return conductors, local edge shoes/posts, J201/HH1 strain restraint, CM5 keepouts and case structure remain. Fitted assembly vs board: register 91.7×99.347×40.4314 mm; harness/service stroke and charger coil cooling separate. No board-edge displacement follows from this top pocket.

**Electrical film/land witness, control only:** [receipt](control-land-film.json) checked all 1,054 numbered identities / 321 named islands, native-vs-film agreement, baseline saved + refill DRC/parity empty, partition film hashes matched the registered plot set. Did not regenerate films in this lane. K301's paired COMs x=162.75/155.25 y=166.55 on harness-fused J201.2 island; paired NC at y=171.55 isolated RUN, paired NO y=161.55 isolated CHARGE_BAT. Coil/GND separate at y=186.55. A single TE terminal per throw changes terminal/land current sharing, **not** just courtyard. Do not reuse both-pad hot-loss model. `net_gate.py` rejects stale proof, bypasses visible as wrongly tied nets, mirrored TE footprint, under-sized holes, missing/split/wrong-name film pin. Exact single contact closed or welded cannot be detected by Gerber DRC/net equality. No power authorization.

### Replay (repository root, no downloads)

`bash review/k301-research/check.sh` reproduces the pinned historical receipts in a temporary disk directory, even after a different active board is adopted. It includes negative controls that swap throws and deliberately put a COM pad on the wrong CAM island. No file on the active hardware is edited.

```
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
# Shapely 2 in this harness (use your own compatible CPython Shapely 2 otherwise):
export PYTHONPATH="$PYTHONPATH:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages"
export PYTHONDONTWRITEBYTECODE=1
python3 review/k301-research/contact_screen.py
python3 review/k301-research/net_gate.py --control
python3 review/k301-research/site.py
# Negative controls; each MUST return nonzero:
python3 review/k301-research/contact_screen.py --require-release
python3 review/k301-research/net_gate.py   # unchanged board is not a TE candidate
```

For a native TE candidate: `site.py --board .../tidyboard.kicad_pcb`; `net_gate.py --board .../tidyboard.kicad_pcb --proof DIR --films ACTUAL_PLOT_DIR`. `--ids` optionally supplies five **native** pad numbers in TE order 1,2,3,4,5; changes in labels alone cannot hide a swapped or mirrored physical land. Default 1/2 coil unordered (no built-in diode), 3 NC/RUN, 4 COM/HARNESS_FUSED_POS, 5 NO/CHARGE_BAT. Geometry verifier permits only a top-mounted rigid rotation *after* one mirror of p3 bottom view, and minimum nominal insertion allowances; tolerance/process review remains required. `--proof` expects registered `gate.json`, `partitions.json[.gz]`, saved/refill JSON like `review/harness-fuse/proof/`, insists all actual files hash to the registered set and all unchanged native pins still agree with film; changed topology is a hard stop for this drop-in scope. `site.py` uses datums B/C from physical TE pads to generate the drawing-bounded model projection; moved unrelated fitted sites or profile require a new full registered mechanical review. Candidate thermal, harness, BBM and safety release never follow from a gate pass.

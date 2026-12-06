# Compacted six-layer harness-fuse carrier — keep existing CAD active

**Disposition: do not promote either layout.** Both are routed native candidates with better total hot copper loss and less laminate, not a cap-enforcement ECO. The larger reduction makes the west host/CM5 and some local thermal/SI margins worse. The smaller fallback nearly preserves the legacy west-contact results, but does not clear the inherited VCONN failure, thermal window and SI comparison. No new qualified or measured 7, 8, 9 or 11 A rating. **Do not order, assemble, power or use these for production.** The active source remains `hardware/size25-six` / `fc8a07c5…`; no new public main. Put the required fuse/covered holder in the battery-positive harness before the accessible lead. J201.1 remains isolated RAW_NEG; keep F500.

[Full native bay project](../../hardware/compact-first-bay/tidyboard.kicad_pro) · [connected bay fallback](../../hardware/compact-first-bay-increment/tidyboard.kicad_pro) · [placement map](native/placement.svg) · [machine-readable comparison](native/comparison.json) · [absolute occupied/cleared area](native/area.json) · [recheck](REPLAY.md).

| Exact comparison, same two faces / six foils | Active `fc8a07c5` | Bay `495d08ae` | Bay-increment `c7f99743` |
|---|---:|---:|---:|
| Routed profile, mm; all R2.5 | 91.70 × 98.70 | **89.82 × 93.95** | **89.90 × 96.90** |
| Native chordized dielectric, mm² | 9045.413 | **8433.212** | **8705.933** |
| Analytic arcs on Gerber, mm² | 9045.425 | 8433.224 | 8705.945 |
| Laminate actually removed, same metric | — | **612.201 mm² / 6.77%** | **339.480 mm² / 3.75%** |
| Installed X × Y × Z, mm | 91.70 × 99.347 × 40.431 | 89.82 × 94.597 × 40.431 | 89.90 × 97.547 × 40.431 |
| Simultaneous supported plug/grip/service XYZ, mm | 161.852 × 178.700 × 62.556 | 159.964 × 173.950 × 62.556 | 160.052 × 176.900 × 62.556 |
| Repeated unmated fixture cell area, mm²/unit | 9667.20 | 9033.42 | 9316.24 |
| Achieved units per 250×250 / 350×450 / 460×610 panel | 4 / 12 / 24 | 4 / 12 / 24 | 4 / 12 / 24 |
| Fitted references plus module; added BOM items | 246 + 1 | 246 + 1; **0** | 246 + 1; **0** |
| Top/bottom fitted-site union, mm² | 3071.77 / 3191.19 | 2975.83 / 3286.50 | 2976.08 / 3286.71 |
| Retired **underside** F201 courtyard now under fitted sites, mm² | 0 | **22.97** | **34.36** |
| Registered PTH (incl vias) / NPTH hits | 783 / 12 | 788 / 12 | 787 / 12 |

**Where the area came from.** Rigid CM5/module/socket cell. Coordinated east and south movement of actual J201/RAW_NEG/shunt/common-drain pair, incumbent G2RL relay, guard, mating connectors and post lands; pad/via-constrained conductor deformation with full refill. On the bay candidate K301 moves 1.112 mm west/2.780 mm north, J201/Q201/Q202/R201 1.888/4.750 mm. R301 and D301 move from top near (156.75,142.66)/(156.75,147.25) to **bottom (166,172)/(173.5,168.5)**. Q201 also flips onto the underside without changing the three pin identities. The 82 Ω coil resistor, existing bidirectional TVS and both relay throws are retained; the old coil wires are removed, not left under a placement overlay. New ADAPTER/COIL runs use ordinary through vias on the signal layers, not the two nominal ground-reference layers. In-land drill sites receive the same local filled/capped process already required by the baseline. No servo regulator, cut, bypass, cap circuit, USB port, protection, accessory or firmware governor added/removed. Reconciled per-reference BOM byte-matches the source, including the nonfitted allowances; new positions are per candidate. No claim of changed unit procurement price or manufacturing yield.

On the larger reduction R301/D301/Q201 occupy 9.14/11.25/2.57 mm² of the **original 119.22 mm² B-side F201 site**; on the fallback 14.08/14.75/5.53. Opposite-face J201 also reaches the old projection (29.93/8.60 mm²). Relative to all old device sites the bay candidate frees **892.40 top / 442.66 bottom mm²** while newly occupying **796.46 / 537.97**, calculated by face-wise geometric difference, not a count of passives. Fitted site = actual registered model XY box union native courtyard, clipped to board; top and bottom are separate budgets. These differences are **not** additional laminate or guaranteed routable area. Bottom occupied area actually rises because three bodies moved there. The guaranteed main-path conductors are not narrowed to buy area; reinforcement increases selected existing track widths without changing their centers or drill tools.

**Depth of attempt.** The 85×90 real six-layer try is preserved as [compressed rejected native and complete DRC](native/rejected-85/). That particular pushed solution had 1476 violations and 100 opens, not a deliverable size. The separate 88.06×93.95 [`wide`](../../hardware/compact-first-wide/) intermediate (5fed54eb…) is physically connected but rejected: two in-land via process mismatches and U500 enters the conservative CM5 underside screen, in addition to markedly worse west-host margins. Exact-size feasibility in another placement is not disproved. The [89.9×96.9 connected checkpoint](../../hardware/compact-first-increment/) before moving the two coil parts also passed the native/film/first-order fit checks. Do not mix its exports with either bay board.

## Like-for-like electrical comparison

Same separate 3S pack/charge/RUN topology and same current sources applied at actual numbered terminals. 80 °C Cu, 90% finished thickness, 18 µm barrels, explicit six-layer connectivity. Joined-path mesh max area .15 mm²; also .30. +5V/return/host solve .075 mm²; also .15 for legacy. Two simultaneously powered USB ports with contact re-distribution, both CC orientations at both ports, CM5 socket contacts, and real shared return. Fine meshes below. Values are electrical **models**, not thermal derating, dynamic regulation, source fuse loss or a fault qualification.

| Positive + return foil/barrel loss W | Active | Bay | Bay-increment |
|---|---:|---:|---:|
| Same mobile 4.5 A at 5 V, 2.5 / 3.0 A J800 (6.667 / 7.409 A input) | 1.2593 / 1.5785 | 1.2217 / 1.5348 | 1.2047 / 1.5114 |
| Same USB priority, 7.0 A at 5 V, 1.4 / 2.0 A J800 (6.624 / 7.516 A input) | 1.2373 / 1.5728 | 1.1904 / 1.5158 | 1.1804 / 1.5011 |
| Baseline simultaneous worst: 8.50 A at 5 V, 2 / 3 A J800 (8.471 / 9.956 A input) | 2.0096 / 2.7595 | 1.9348 / 2.6639 | 1.9175 / 2.6351 |
| Separate adapter/charge 3 / 2.4 A path | .7369 | .6775 | .7185 |

The six series board sections from J201.2→K301.11, K301.12→Q301.3, Q301.2→Q900.3 and Q202.2→Q201.2, Q201.3→R201.2, R201.1→J201.1 sum to **18.744 / 17.704 / 17.663 mΩ** (active / bay / fallback). Scaled to **9 / 11 A**: active 168.7/206.2 mV, bay 159.3/194.7 mV, fallback 159.0/194.3 mV. That is *only* those foil/barrel portions, not BMS FETs, shunt package, relay contact, guard or harness/holder. The R201 nominal 2 mΩ still dissipates .162/.242 W at 9/11 A. K301 contact loss adds **.81/1.21 W per assumed 10 mΩ** at those currents; not a guaranteed hot/lifetime resistance, not a DC hot-switch rating, not evidence that source OCP limits transient peaks. Current partition and local heat have not stayed uniform: SHUNT_LOW is about 2.095 mΩ vs 1.848 for instance. The frozen heat-window tables measure actual per-component local assigned-net copper after *both* drill sets. Larger reduction loses 28.33 mm² mounted-face assigned foil at K301 (sum across six −62.99); the fallback loses 18.14 (sum −47.37). No junction or contact temperature credit for lower summed loss.

**Selection blockers.** At 4.96 V source the legacy hot contact minima over all modes/orientations are:

| V at terminals | Active | Bay | Bay-increment |
|---|---:|---:|---:|
| J530 VBUS | 4.75879 | 4.76828 | 4.76718 |
| J611 VBUS | 4.75372 | **4.75135** | 4.75428 |
| CM5 | 4.86164 | **4.85930** | 4.86193 |
| J530 VCONN | 4.70168 | 4.71107 | 4.70991 |
| J611 VCONN | 4.60294 | **4.59996** | **4.60289** |

At the same USB-priority steady point, J611 VBUS is 4.76814/4.76649/4.76877; loaded VCONN1 is 4.61740/4.61514/4.61742 V. Mobile steady J611 VBUS is 4.91214/4.91083/4.91227. The same loads were **not** replaced by a 7 A hard clamp or by an ideal on-board power source. All options still fail the existing loaded ≥4.75 V VCONN screen. The fallback's −0.049 mV worst VCONN1 difference is **smaller than** the ~0.63 mV maximum host mesh shift; not proof of improvement or an attributable real-current limit. Bay's west-port drop regression is material compared with that mesh sensitivity. Protecting both ports and CM5 matters more than the aggregate 1.93 W result. The same active input, guard and servo protection components, contact and case-temperature uncertainties persist.

Compiled high-speed reports in each evidence directory include actual width/gap sections, named plane projection *after drill removal*, nearest connected return via and native full signed pad paths. Worst J530 USB30_D length proxy rises **4.110→4.985 / 4.196 mm**; HDMI clock proxy ~0→−.061/−.139 mm. Shorter board is not proof of SI improvement. Neither fitted option has a new mated eye/BER, TDR, EMI or switching-transient qualification. Leave the incumbent active until the local feed/return/thermal and SI regressions are fixed or independently bounded. Incumbent selection itself does not clear its known VCONN, hot-throw, servo, harness or mobile safety holds.

## Manufacturing and mechanical boundaries

For **both actual finalists**: 0 saved and 0 fresh-refill all-severity DRC/0 opens/0 schematic parity; no exclusions added. Same 41 inherited ERC identities. All six plotted copper foils + PTH + NPTH and slot endpoints/profile registered to native; **1054** numbered identities / **321** pure physical named islands match the frozen harness-fuse source XML, native pad-by-pad and compiled copper, not just a ratsnest check. Process-hole, land filling/capping and stencil checks repeated on films. Independent all-mounted export: **246 production BOM placements + official CM5R5**, 247 checked STEP occurrences and axes/heights (including reversed Q201 and R301/D301). Actual BRep intersections find only the intended two socket/module mating overlaps; zero unintended intersections / zero failed boolean tests. No 3D collision claim about an unmodeled chassis or generic cable. Each receipt carries its board and model hashes.

Horizontal insertion/grip and port-to-port sweeps, keyed connectors, vertical approach, 4 mm CM5 clearances and relocated M3 lands were checked at the resulting poses. Static split-lid/base support shoes were **recomputed** for each route on its true outline and checked against the mounted STEP; six support shoes / 12 case features, no interfering component volume. Not all flanks have room; native backup support drawing, assembled envelope and per-reference screw clearances are not mechanical load tests. Tightest conservative 3.2-mm-tool-to-fitted-body XY margin over the four posts drops from .905 mm to **.638 / .724 mm**. Real board strain, screw preload, drop/shock, K301 contact bounce and XT60 grip/side-load still need qualification. Mandatory keyed wire colors/pins, pack-end fuse/holder selection/interruption/I²t/coordination and tested wiring are unchanged requirements.

# Inspect the committed carrier, offline only

Use repository root, KiCad **10.0.8** from Seeed workstation's environment, disk-backed scratch and the existing verified private STEP libraries. Standard system KiCad 9 is not an equivalent refill. Do not run against a live system; no network, ordering, fabrication or upload. In the final source, board-only connector/CM5 references and BOM are reconciled explicitly.

```bash
python3 -B review/compact-hybrid-bare/verify.py
python3 -B review/compact-hybrid-bare/verify.py --private /var/tmp/minimal-hybrid 7
# Must refuse:
python3 -B review/compact-hybrid-bare/verify.py --release
```

Fresh reproduction starts from the saved **committed** `hardware/compact-first-bay/tidyboard.kicad_{pcb,sch,pro,dru}` and all of its sheets/footprints, not a refilled parent board with a substituted schematic. Use a new private root outside any checkout; allow several GB working space and sufficient time for OCC boolean tests. The evidence files are public scalar outputs only; never commit or upload private drawings/images. `collect.py` writes regenerated metrics beneath `review/compact-hybrid-bare/evidence/` locally so use a disposable clone/treat the old evidence as read-only when comparing.

```bash
W=$(mktemp -d /var/tmp/hybrid-bare-independent.XXXXXX); chmod 700 "$W"; export W; D=review/compact-hybrid-bare
bash "$D/cam.sh" "$W/cam1"    # fresh saved/refill all severity parity DRC, ERC, XML, 13 Gerbers + job, both Excellons
bash "$D/sim.sh" "$W/hot1" hot
bash "$D/sim.sh" "$W/feed1" feed
bash "$D/models.sh" "$W/fit1" # isolated all-fit assembly STEP and three populated views
bash "$D/post.sh" "$W" 1        # native⇔schem⇔X2 checks, local thermal, SI, plugs, optional sink, cost, collector
python3 -B "$D/verify.py" --private "$W" 1
```

`cam.sh` forces an independent expected pin set from the entire unmodified control native *plus* the intentional six pin reassignments/21 new pins. It does not reuse a footprint/net count as a physical partition. Tool stack and paths (`env.sh`): FEM environment numpy/scipy/shapely/triangle, Seeed KiCad 10 with native libs/gerbonara, build123d/OCP CAD interpreter. The private harness/bay overlay is checked by fixed digest and exact per-ref pose/pad signature/asset registration for the unchanged 247 installed parts. Seven new assets/terminal origins come from the actual candidate. These private controls/model assets and dated 4 Dec local FTS catalog are prerequisites (see `models.sh`, `orient.py`, `cost.py`); no online fallback. Timestamped plots may differ on replay; compare the freshly reconstructed pin graph and physical measures, not timestamps. Reuse no pre-ECO copper or photographs.

Design history only: stage `ca1e1c5` placed and routed the shares on the packed bay; `4c73f55` recovered branch flight length, added contact spreaders and revised fill/cap from actual plotted intersections; `7f2620d` recovered protected feed, parallel bias and exact 0402 precision divider; `5bd1cbb` closed J530 return distances. Do not rerun the historical one-shot build on the final hardware. Final saved/refill DRC and CAM apply only to the article identified by `evidence/summary.json`. The old four-board comparison and the old thermal/port hashes were pre-ECO; they neither validate this article nor nominate a different board.

# Recheck this native without exporting or ordering anything externally

Use the project `hardware/compact-hybrid/tidyboard.kicad_pro` and its own symbol/footprint libraries, not the historical donor project or the former control’s BOM. The final PCB digest is in [`evidence/gate.json`](evidence/gate.json). The publicly distributable board contains local package geometry; fully populated vendor model files/images must remain private. All inspections below are offline; no build or release. From the clone root:

```sh
python3 -B review/compact-hybrid/verify.py
# Private *new* disk scratch, outside any checkout. Do not modify the final PCB.
W=$(mktemp -d /var/tmp/compact-hybrid-check-XXXXXX); umask 077
mkdir -p "$W/tmp";export TMPDIR="$W/tmp" KICAD_CONFIG_HOME="$W/cfg" XDG_CACHE_HOME="$W/cache"
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TB_KI; test "$(kicad-cli version)" = 10.0.8
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export PYTHONPATH="$PWD/hardware/tidyboard/tools:$PWD/manufacturing/size25:$PYTHONPATH:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages"
B=hardware/compact-hybrid/tidyboard.kicad_pcb; before=$(sha256sum "$B")
bash review/compact-hybrid/cam.sh "$W/strap-cam"
bash review/compact-hybrid/fem.sh "$W/strap-sim" feed
bash review/compact-hybrid/fem.sh "$W/bias-sim" hot
python3 -B review/compact-hybrid/feedback.py "$B" "$W/bias-sim" >"$W/feedback.json"
python3 -B review/compact-hybrid/assembly.py "$W/strap-fit"
bwrap --bind / / --ro-bind "$TB_KI/lib/x86_64-linux-gnu/kicad/plugins/3d" /usr/lib/x86_64-linux-gnu/kicad/plugins/3d kicad-cli pcb export step --no-board-body -o "$W/strap-fit/native-all.step" "$W/strap-fit/assembled.kicad_pcb"
CAD="$HOME/.local/share/uv/tools/print-check-toolkit/bin/python"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" -B review/compact-hybrid/fitted.py "$W/strap-fit" "$W/strap-cam"
python3 -B review/compact-hybrid/render.py "$W/strap-fit"
python3 -B review/compact-hybrid/lands.py "$W" >"$W/module-lands.json"
python3 -B manufacturing/size25/six/shoes.py "$B" "$W/strap-cam/fit.json" >"$W/shoes.json"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" -B review/compact-route/lips.py "$W/strap-fit" "$W/shoes.json" "$W/lips.step" >"$W/lips.json"
env -u PYTHONPATH -u LD_LIBRARY_PATH "$CAD" -B review/compact-first/cooling.py "$HOME/.cache/tidyboard-nest-recovery-F2TKbt/argo-carrier-src/Argo CM5 Heatsink.step" "$W/cooling.json" "$W/strap-fit"
python3 -B review/compact-hybrid/collect.py "$W" "$W/scalars"
test "$before" = "$(sha256sum "$B")"
```

Do not skip the 3D booleans, missing fonts/printed warnings review, films/drills or exact-net partition check when replaying. Saved/refill use the real project rules. `collect.py` compares all ERC warning category/description/pin identities to the original donor rather than suppressing them; fresh signed net partitions are matched to the independently constructed and XML-checked 1,113-pin oracle. Compare plot content/partitions and tolerances, not regenerated timestamps. The final receipt distinguishes SI geometry from impedance and local copper from actual thermal capacity. Reopen the four private images for visual inspection. The real fully populated article has two intended CM5 mate overlaps and a known cooler collision for too-small TIM, not zero intersections under every option.

Constructive CAD history: `d06f16f` first native transplant with collisions, `cebafa1` repaired launches/passive placements/sense/planes, `0d8a71d` SI and divider/mask changes, `28d2859` process reconciliation and `64a3a2a` final parallel straps. Earlier geometry is not another active board. Regeneration heuristics are stage-specific (e.g. renumbered new tracks may get fresh UUIDs). The 54 before-cap mismatch rows come from the actual **precap stage**, not a census imported from donor: on that board the cap edit asserted byte identity after stripping just the process flags. Its separate receipt is provenance only. Subsequent straps were re-refilled and re-plotted on their own final hash. The unchanged support shoe geometry matches the compact-bay fixture; the actual STEP back-read used all 263 occurrences, not that older assembly.

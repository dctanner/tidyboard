"""Measure whole transfer section on both actual CAD revisions, including separate reverse blocker."""
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import pcbnew as k
from shapely import box, union_all

if not __debug__: raise SystemExit('refuse optimized Python')
ROOT=Path(__file__).resolve().parents[2]
R=ROOT/'review'
spec=importlib.util.spec_from_file_location('budget',R/'space-budget/area.py'); budget=importlib.util.module_from_spec(spec); spec.loader.exec_module(budget)
checks=json.loads((R/'k301-relay/proof/attestation.json').read_bytes()); trial_fit=json.loads((R/'k301-relay/proof/assembly.json').read_bytes()); fit=json.loads((R/'harness-fuse/proof/solid-fit.json').read_bytes())
assert trial_fit['unchanged_boxes']==246 and trial_fit['max_unchanged_corner_component_error_mm']==0
refs=sorted(r['ref'] for r in csv.DictReader((R/'space-budget/current/parts.csv').open()) if r['section']=='D')
boards=[ROOT/'hardware/size25-six/tidyboard.kicad_pcb',Path(sys.argv[1])]; out={}
for name,path in zip(('selected_and_before','quarantined_TE'),boards):
    te=name=='quarantined_TE'; digest=hashlib.sha256(path.read_bytes()).hexdigest(); assert digest==(checks['board'] if te else fit['board_sha256'])
    b=k.LoadBoard(str(path)); outline=budget.outline(b); sites={}
    for r in refs:
        f=b.FindFootprintByReference(r); assert not f.IsFlipped(); lo,hi=(trial_fit['relay_bbox_xyz_y_up_mm'] if te and r=='K301' else fit['occurrence_boxes_xyz_y_up_mm'][r]); sites[r]=budget.shape(f.GetCourtyard(k.F_CrtYd)).union(box(lo[0],-hi[1],hi[0],-lo[1])).intersection(outline)
    group=union_all([sites[r] for r in ['K301','R301','D301']]); out[name]=dict(board_sha256=digest,outline_mm2=outline.area,by_ref_mm2={r:s.area for r,s in sites.items()},switch_group_mm2=group.area,section_D_union_mm2=union_all(list(sites.values())).area)
print(json.dumps(out,indent=2))

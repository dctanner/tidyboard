"""Independently reopen every component of the exact private native STEP and retest all pairs.
Input rectangles are ONLY used to join refs and to reject provably disjoint parts; all
positive broad-phase intersections get a solid/solid volume test. No chassis or tolerances.
"""
import gzip, hashlib, itertools, json, math, sys
from pathlib import Path
from build123d import import_step
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
D=Path(__file__).resolve().parent;R=D.parents[1];name=sys.argv[1];output=Path(sys.argv[2]);H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
J=lambda p:json.loads(gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes())
if name=='power':
    rec=J(R/'review/compact-power/data/solid.json');expected=rec['boxes'];sha=rec['native_sha256'];step=Path('/var/tmp/pwrcf/fit6/native-all.step');sh=rec['step_sha256'];b=R/'hardware/compact-power/tidyboard.kicad_pcb'
else:
    rec=J(R/'review/compact-route/native'/name/'source-lock.json');expected=J(R/'review/compact-route/native'/name/'solid-fit.json.gz')['occurrence_boxes_xyz_y_up_mm'];step=Path(rec['private_artifact_dir'])/'native-all.step';sh=rec['step_sha256'];sha=rec['sha256'];b=R/rec['board']
assert H(b)==sha and H(step)==sh

def box(s):
    b=s.bounding_box();return tuple(b.min),tuple(b.max)

def hit(a,b):return all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>.00001 for i in range(3))

parts={};boxes={};solids={};pairs=0;checked=0;count=0;overlaps=[]
for s in import_step(str(step)).children:
    bb=box(s);r,=[r for r,ab in expected.items() if all(abs(i-j)<.0001 for a,b in zip(bb,ab) for i,j in zip(a,b))]; assert r not in parts
    parts[r]=s;boxes[r]=bb
assert len(parts)==len(expected)==(263 if name=='power' else 247) and parts['MODULE1'].label=='CM5R5-display-soldermask'
for a,b in itertools.combinations(sorted(parts),2):
    count+=1
    if not hit(boxes[a],boxes[b]):continue
    checked+=1;volume=0
    for ref in (a,b):
        if ref not in solids:solids[ref]=[(s,box(s)) for s in parts[ref].solids()]
    for sa,ba in solids[a]:
        for sb,bb in solids[b]:
            if not hit(ba,bb):continue
            pairs+=1;cm=BRepAlgoAPI_Common(sa.wrapped,sb.wrapped);assert cm.IsDone(),(a,b);p=GProp_GProps();BRepGProp.VolumeProperties_s(cm.Shape(),p,True);volume+=abs(p.Mass())
    if volume>1e-5:overlaps.append(dict(refs=[a,b],volume_mm3=round(volume,6)))
assert [r['refs'] for r in overlaps]==[['CN1','MODULE1'],['CN2','MODULE1']],overlaps
output.write_text(json.dumps(dict(board_sha256=sha,step_sha256=sh,occurrences=len(parts),all_component_pairs=count,overlapping_AABB_pairs=checked,solid_pairs_tested=pairs,boolean_failures=0,unintended_collisions=0,only_mating_overlaps=overlaps),indent=2)+'\n')

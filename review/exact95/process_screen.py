"""Check plotted in-land drill sites against the saved filled/capped via flags.
Do not convert mismatch to a fabrication instruction. Count physical openings on
both faces of the inspection paste films on a hypothetical 80um stencil.
"""
import json,sys,hashlib
from pathlib import Path
import pcbnew as k
from shapely import union_all,get_parts
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'manufacturing/argo-process'))
from plot_check import geom,read_x2,lookup
B,W=map(Path,sys.argv[1:3]);b=k.LoadBoard(str(B));features=json.loads((W/'features.json').read_text());holes=json.loads((W/'holes.json').read_text());via={v.m_Uuid.AsString():v for v in b.GetTracks() if isinstance(v,k.PCB_VIA)}
keys={(round(z['xy'][0],6),round(z['xy'][1],6)) for z in features['plated_in_land']};mismatch=[];types={}
for z in holes:
    inside=(round(z['x'],6),round(z['y'],6)) in keys
    if inside:types[z['kind']]=types.get(z['kind'],0)+1
    if z['kind']!='via':continue
    v=via[z['id']];filled=v.GetFillingMode()==k.FILLING_MODE_FILLED;capped=v.GetCappingMode()==k.CAPPING_MODE_CAPPED
    if not filled==capped==inside:mismatch.append(dict(id=z['id'],x=z['x'],y_up=z['y'],in_plotted_land=inside,filled=filled,capped=capped))
stencil={}
for ext in ('gtp','gbp'):
    apertures=get_parts(union_all([geom(o) for o,_ in read_x2(lookup(W/'films','*.'+ext))]));ratios=[p.area/(.080*p.length) for p in apertures];stencil[ext]=dict(count=len(ratios),minimum_ratio=min(ratios),below_0p66=sum(r<.66 for r in ratios))
print(json.dumps(dict(board_sha256=hashlib.sha256(B.read_bytes()).hexdigest(),registered_drills=features['registered_drills'],unique_in_land_by_kind=types,mismatches=mismatch,stencil=stencil),indent=2))

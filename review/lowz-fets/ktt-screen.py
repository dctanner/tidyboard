"""Nearby XY-only D2PAK first-pass fit at the old drain, all component shadows (not a substitute for laying out terminals/keying). Drawing KTT0002A overall 15.5 x 10.26 max, 0.25 mm process margin all around. Exclude modeled interposer CM5 overlap above fine parts from courtyard surrogate; still need full 3D if a position passes."""
from pathlib import Path
import json,itertools,pcbnew as k
from shapely.geometry import box
D=Path(__file__).resolve().parent;W=Path('/var/tmp/hybrid-selection-dz12OC/promoted/fit1');items=json.loads((W/'assembly.json').read_text())['items'];geom=json.loads((W/'solid.json').read_text())['boxes'];b=k.LoadBoard(str(D.parents[1]/'hardware/compact-bias/tidyboard.kicad_pcb'));out={}
for r in json.loads((D/'poses.json').read_text()):
 f=b.FindFootprintByReference(r);p=f.FindPadByNumber('2').GetPosition();x0,y0=p.x/1e6,-p.y/1e6;obs={s:box(v[0][0],v[0][1],v[1][0],v[1][1]) for s,v in geom.items() if s not in [r,'MODULE1'] and items[s]['side']==items[r]['side']};best=None;legal=0
 for i,j,wh in itertools.product(range(-4,5),range(-4,5),[(16,10.76),(10.76,16)]):
  x,y=x0+i*.5,y0+j*.5;g=box(x-wh[0]/2,y-wh[1]/2,x+wh[0]/2,y+wh[1]/2);hits={s:round(g.intersection(h).area,4) for s,h in obs.items() if g.intersects(h)};legal+=not hits;key=(sum(hits.values()),i*i+j*j,i,j,wh)
  if best is None or key<best[0]:best=key,hits
 out[r]=dict(sampled=162,shadow_clear=legal,best_offsets_xy=list(best[0][2:4]),offset_unit_mm=.5,best_clearance_box=best[0][-1],overlap_mm2_by_ref=best[1]);
print(json.dumps(out,indent=2))

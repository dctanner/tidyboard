"""Tie isolated outer ground regions back to reference planes using real registered ground-only barrels; never pierce a keepout or acoustic port."""
import os,json,math,shapely as s
from geometry import *
W=Path(os.environ['TMPDIR']).parent;A=Path(project);b=k.LoadBoard(str(A/'tidyboard.kicad_pcb'));reg=s.box(96.8,100,186.8,194);obs=copper(b,reg,True);tree=s.STRtree([g for l,rows in obs.items() if l!='drill' for g,n in rows if n!='GND' and not n.startswith('FILL:')]);dt=s.STRtree([g for g,n in obs['drill']]);gnd='GND';G=b.FindNet(gnd);groundtouch=[s.Point(xy(t.GetPosition())).buffer(t.GetWidth(0)/2e6) for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()==gnd];groundtouch+= [s.Point(xy(p.GetPosition())).buffer(.2) for f in b.GetFootprints() for p in f.Pads() if p.GetDrillSize().x and p.GetNetname()==gnd];st=s.STRtree(groundtouch);vias=[];left=[];N=0
for l in (0,2):
 pads=[p for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(l) and p.GetNetname()==gnd];ptree=s.STRtree([s.union_all(list(polys(p.GetEffectivePolygon(l)))) for p in pads]);pl=[g for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()==gnd and z.IsOnLayer(l) for g in polys(z.GetFilledPolysList(l))];planes=s.union_all([g for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname()==gnd and z.IsOnLayer(4 if l==0 else 10) for g in polys(z.GetFilledPolysList(4 if l==0 else 10))]);
 for g in pl:
  if len(st.query(g,predicate='intersects')) or g.area<.012:continue
  ii=ptree.query(g,predicate='intersects'); mp=[pads[i].GetParentFootprint().GetReference()+'.'+pads[i].GetNumber() for i in ii];
  if not ii.size or not any(r.split('.')[0] in parts for r in mp):continue
  N+=1;x,y,X,Y=g.bounds;possible=[];pts=[g.representative_point()]+[s.Point(xx,yy) for xx in np.arange(x+.05,X,.15) for yy in np.arange(y+.05,Y,.15)];
  for p in pts:
   if not g.covers(p) or not planes.covers(p) or not reg.buffer(-.9).covers(p):continue
   if len(tree.query(p,predicate='dwithin',distance=.458)) or len(dt.query(p,predicate='dwithin',distance=.385)) or any(p.distance(s.Point(v))<.76 for v in vias):continue
   possible.append((int(len(ptree.query(p,predicate='dwithin',distance=.26))==0),p.distance(g.boundary),p.x,p.y))
  if not possible:left.append((l,mp,g.area));continue
  _,_,xx,yy=max(possible);v=k.PCB_VIA(b);v.SetNet(G);v.SetViaType(k.VIATYPE_THROUGH);v.SetPosition(vec((xx,yy)));v.SetWidth(500000);v.SetDrill(250000);v.SetUuid(k.KIID(uid('newGND'+str(N))));b.Add(v);vias.append((xx,yy));print('stitched',l,mp,xx,yy,flush=True)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(A/'tidyboard.kicad_pcb'),b);print('left',left);json.dump(dict(added=vias,unresolved=left),open(W/'stitches.json','w'),indent=1)

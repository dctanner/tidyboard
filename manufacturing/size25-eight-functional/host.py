"""Restore J530 switched VBUS only. Separate P0 from H1 and service VBUS, add full-thickness landings outside SMT, outward GND reference retained. Native pin/island witness is not a voltage rating."""
import sys,json,math,itertools,uuid,hashlib
from pathlib import Path
from build import k,xy,N,V
import clearance
from shapely import MultiPoint

def main(board,out):
 b=k.LoadBoard(str(board));clearance.layers=tuple(b.GetEnabledLayers().CuStack());assert len(clearance.layers)==8;ix=clearance.Index(b);n='P0_VBUS';node=(151.765,114.295);u=b.FindFootprintByReference('U530');net=b.FindNet(n).GetNetCode();smd=[p.GetEffectiveShape(p.GetLayer()) for p in b.GetPads() if not p.GetDrillSize().x and (p.IsOnLayer(k.F_Cu) or p.IsOnLayer(k.B_Cu))];assert any(t.GetNetname()==n and (xy(t.GetEnd())==node or xy(t.GetStart())==node) for t in b.GetTracks());pts=[];routes=[];uid=lambda s:k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'size25-port0:'+s)));keep=[]
 for x,y in sorted(itertools.product(range(-20,22),repeat=2),key=lambda p:math.hypot(*p)):
  q=(round(node[0]+.16*x,6),round(node[1]+.16*y,6));
  if not all(ix.clear(n,l,.65,q,q,.2) for l in clearance.layers):continue
  if any((x-q[0])**2+(y-q[1])**2<(r+.15+.451)**2 for x,y,r in ix.holes):continue
  if any(k.SHAPE.Collide(k.SHAPE_CIRCLE(V(q),325000),s,40000) for s in smd):continue
  if not ix.clear(n,k.F_Cu,.55,node,q,.2):continue
  v=k.PCB_VIA(b);v.SetUuid(uid(repr(q)));v.SetPosition(V(q));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetWidth(650000);v.SetDrill(300000);v.SetNetCode(net);b.Add(v);ix.insert(v);pts.append(q);
  t=k.PCB_TRACK(b);t.SetUuid(uid('lead'+repr(q)));t.SetStart(V(node));t.SetEnd(V(q));t.SetLayer(k.F_Cu);t.SetWidth(550000);t.SetNetCode(net);b.Add(t);ix.insert(t);routes.append([node,q]);
  if len(pts)==3:break
 if len(pts)<2:raise ValueError(('no two-barrel entry, do not narrow/single-barrel substitute',pts))
 vv=[xy(t.GetPosition()) for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and t.GetNetname()==n];poly=MultiPoint(vv).convex_hull.buffer(1.45,quad_segs=2);z=k.ZONE(b);z.SetUuid(uid('P0 local L6 distribution'));z.SetLayer(k.In5_Cu);z.SetNetCode(net);z.SetAssignedPriority(74);z.SetLocalClearance(250000);z.SetMinThickness(250000);z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.Outline().NewOutline();
 for x,y in list(poly.exterior.coords)[:-1]:z.Outline().Append(V((x,y)))
 b.Add(z);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());b.BuildConnectivity();c=b.GetConnectivity();pp=[p for p in b.GetPads() if p.GetNetname()==n];assert {N(p) for p in pp}=={N(t) for t in c.GetConnectedItems(pp[0]) if t.GetClass()=='PAD' and t.GetNumber()},'P0 still split/short; reject';assert k.SaveBoard(str(board),b);out.write_text(json.dumps(dict(board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),net=n,new_conventional_barrels_mm=pts,barrel_finished_bore=.30,land_mm=.65,top_branches_mm=routes,branch_width_mm=.55,local_L6_sheet_mm2=z.GetFilledPolysList(k.In5_Cu).Area()/1e12,pads=[p.GetParentFootprint().GetReference()+'.'+p.GetNumber() for p in pp],limits='Preliminary positive path only; thermal/DC/current sharing/contact/return/SI not qualified.'),indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))

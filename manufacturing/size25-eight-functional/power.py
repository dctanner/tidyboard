"""Fabricable trial hot distribution, not a current or thermal rating. +5V remains upstream of both independent switches. Bound added sheets to actual via banks. No raw pack flood or punt across a shunt, fuse, relay, backflow switch or guard."""
import math,json,collections,hashlib,sys,uuid
from pathlib import Path
from shapely import MultiPoint,box as rect,Polygon
from cells import k,xy,S
from build import Index,V,X,Y,W,H,N,inside
from stack import MAP

def run(board,out):
 b=k.LoadBoard(str(board));ls=list(b.GetEnabledLayers().CuStack());assert len(ls)==8;b.BuildConnectivity();c=b.GetConnectivity();ix=Index(ls);holes=[];smd=[];pt=[]
 for t in [*b.GetPads(),*b.GetTracks()]:
  ix.insert(t,None)
  if isinstance(t,k.PCB_VIA):holes.append(k.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2))
  elif isinstance(t,k.PAD) and t.GetDrillSize().x:holes.append(t.GetEffectiveHoleShape())
  elif isinstance(t,k.PAD) and (t.IsOnLayer(k.F_Cu) or t.IsOnLayer(k.B_Cu)):smd.append(t)
 uid=lambda s:k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'functional8-distribution:'+s)))
 def via(p,n,vs):
  tr=k.PCB_VIA(b);tr.SetUuid(uid(str((p,n))));tr.SetPosition(V(p));tr.SetViaType(k.VIATYPE_THROUGH);tr.SetLayerPair(k.F_Cu,k.B_Cu);tr.SetWidth(650000);tr.SetDrill(300000);tr.SetNetCode(b.FindNet(n).GetNetCode());
  if ix.collision(tr,None,.215) or any(k.SHAPE.Collide(k.SHAPE_CIRCLE(V(p),150000),h,451000) for h in holes):return False
  if any(not (r.GetNetname()==n and r.GetParentFootprint().GetReference()=='Q900') and k.SHAPE.Collide(k.SHAPE_CIRCLE(V(p),325000),r.GetEffectiveShape(r.GetLayer()),20000) for r in smd):return False
  tr.SetCappingMode(k.CAPPING_MODE_CAPPED);tr.SetFillingMode(k.FILLING_MODE_FILLED);b.Add(tr);ix.insert(tr,None);holes.append(k.SHAPE_CIRCLE(V(p),150000));vs.append(p);return True
 q=b.FindFootprintByReference('Q900');p=next(t for t in q.Pads() if t.GetNetname()=='+PACK_RUN');px,py=xy(p.GetPosition());farm=[]
 for dx,dy in [(0,0),(-1.3,0),(1.3,0),(0,-1.3),(0,1.3),(-1.3,-1.3),(1.3,1.3),(-1.3,1.3),(1.3,-1.3),(-2,0),(2,0),(0,-2),(0,2)]:
  if len(farm)>=6:break
  via((round(px+dx,6),round(py+dy,6)),'+PACK_RUN',farm)
 # Template aperture offsets and pin identities do not change. Plane wells are on L3 (5V) and L6 (switched pack + regulated 12V); keep broad GND on L2/L7.
 add=[];profile=rect(X+.4,Y+.4,X+W-.4,Y+H-.4)
 for name,l,margin,rank,refs in [('+5V',k.In2_Cu,3.5,61,['U500','CN1','U12','U530']),('+PACK_RUN',k.In5_Cu,3.0,62,['Q900','U510','F500']),('+12V_SERVO',k.In5_Cu,2.5,63,['C527','U905'])]:
  points=[];vs=[];refs0=[]
  for r in refs:
   f=b.FindFootprintByReference(r)
   for pad in f.Pads():
    if pad.GetNetname()!=name:continue
    points.append(xy(pad.GetPosition()));refs0.append([r,pad.GetNumber()]);
    vs.extend([xy(t.GetPosition()) for t in c.GetConnectedItems(pad) if t.GetClass()=='PCB_VIA' and t.GetNetname()==name]);
  if name=='+PACK_RUN':vs+=farm
  assert refs0 and vs
  poly=MultiPoint(points+vs).convex_hull.buffer(margin,quad_segs=2).intersection(profile);z=k.ZONE(b);z.SetUuid(uid(name));z.SetLayer(l);z.SetNetCode(b.FindNet(name).GetNetCode());z.SetAssignedPriority(rank);z.SetLocalClearance(230000);z.SetMinThickness(250000);z.SetPadConnection(k.ZONE_CONNECTION_FULL);o=z.Outline();o.NewOutline();
  for x,y in list(poly.exterior.coords)[:-1]:o.Append(V((x,y)))
  b.Add(z);add.append([name,k.LayerName(l),refs0,len(set(vs))]);
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(board),b);A={z.GetNetname():z.GetFilledPolysList(z.GetLayer()).Area()/1e12 for z in b.Zones() if z.GetAssignedPriority() in (61,62,63)};b.BuildConnectivity();c=b.GetConnectivity();w={}
 for n,a,d in [('+5V','U500','U530'),('+5V','U500','U12'),('+5V','U500','CN1'),('+PACK_RUN','Q900','U510'),('+PACK_RUN','Q900','F500'),('+12V_SERVO','C527','U905'),('P0_VBUS','U530','J530'),('H1_VBUS','U12','J611')]:
  ap=[p for p in b.FindFootprintByReference(a).Pads() if p.GetNetname()==n];dp=[p for p in b.FindFootprintByReference(d).Pads() if p.GetNetname()==n];assert ap and dp;(w.setdefault(n,{}))[a+':'+d]=all(N(v) in {N(t) for t in c.GetConnectedItems(u)} for u in ap for v in dp)
 j={'board_sha256':hashlib.sha256(board.read_bytes()).hexdigest(),'retained_separate_nets':['+5V','H1_VBUS','P0_VBUS','SERVICE_VBUS_ISO'],'through_vippo_Q900_tab':farm,'finished_hole_mm':.3,'land_mm':.65,'required_fill_cap':True,'new_sheet_anchors':add,'filled_sheet_area_mm2':A,'native_positive_paths_not_voltage_or_current_proof':w};out.write_text(json.dumps(j,indent=1)+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:3]))

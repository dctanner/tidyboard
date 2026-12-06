"""Radial plane fan-outs to isolated regulated and ground pads. Through vias, no new in-land barrels. DRC/plane and contact solve required downstream."""
import pcbnew as k,json,os,math,uuid,sys,hashlib
from pathlib import Path
from shapely import Polygon,Point,LineString,STRtree,union_all
O=Path(os.environ['TMPDIR']); B=O/'project/tidyboard.kicad_pcb';b=k.LoadBoard(str(B)); report=json.loads((O/'clean/drc.json').read_text());mm=lambda p:(p.x/1e6,p.y/1e6);V=lambda p:k.VECTOR2I(*[round(t*1e6) for t in p]);uid=lambda s:k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'eight-core/fan/'+s))); D={p.m_Uuid.AsString():p for p in b.GetPads()}; objects=[];layers=[*b.GetEnabledLayers().CuStack()];border=b.GetBoardEdgesBoundingBox();box=(border.GetLeft()/1e6+.98,border.GetTop()/1e6+.98,border.GetRight()/1e6-.98,border.GetBottom()/1e6-.98)
for p in [*b.GetPads(),*b.GetTracks()]:
 ispad=isinstance(p,k.PAD);n=p.GetNetname();active=[];data=[]
 for l in layers:
  if not p.IsOnLayer(l):continue
  ps=k.SHAPE_POLY_SET();p.TransformShapeToPolygon(ps,l,0,2000,k.ERROR_OUTSIDE);gg=[]
  for i in range(ps.OutlineCount()):
   c=ps.Outline(i);gg.append(Polygon([mm(c.CPoint(j)) for j in range(c.PointCount())]).buffer(0))
  active.append(l);data+=gg
 if data:objects.append((union_all(data),set(active),n,ispad or isinstance(p,k.PCB_VIA)))
tree=STRtree([x[0] for x in objects]);added=[];chosen=set()
lock={}
if '--locked' in sys.argv:
 assert hashlib.sha256(B.read_bytes()).hexdigest()=='ec947e634cf4d84b7639276a7d31f5d7e9fba453cb6c549510817952f6f001c4';targets=json.loads((Path(__file__).parent/'checkpoints/fan-targets.json').read_text());lock={r['uuid']:tuple(r['via_nm']) for r in targets};assert len(lock)==90
 # KiCad can choose a different equally connected ground pad as a ratsnest representative. Replay the selected actual targets, still running full obstacle checks.
 rows=[{'items':[{'uuid':s}]} for s in lock]
else:rows=report['unconnected_items']
for row in rows:
 for item in row['items']:
  id=item['uuid'];p=D.get(id)
  if not p or id in chosen or p.GetNetname() not in ('+5V','GND') or p.GetDrillSize().x>0:continue
  chosen.add(id);xy=mm(p.GetPosition());l=p.GetParentFootprint().GetLayer();n=p.GetNetname();w=.70 if n=='+5V' else .4; key=p.GetParentFootprint().GetReference()+'-'+p.GetNumber()+'-'+id[:8];q=None
  for d in (.65,.85,1.05,1.25,1.5,1.8,2.1,2.45,2.85,3.25,3.8,4.5):
   for angle in (0,90,180,270,45,135,225,315,22.5,67.5,112.5,157.5,202.5,247.5,292.5,337.5):
    qx,qy=xy[0]+d*math.cos(math.radians(angle)),xy[1]+d*math.sin(math.radians(angle));
    if lock and (round(qx*1e6),round(qy*1e6))!=lock[id]:continue
    if not (box[0]<qx<box[2] and box[1]<qy<box[3]):continue
    dot=Point(qx,qy).buffer(.30+.24);seg=LineString([xy,(qx,qy)]).buffer(w/2+.22);ok=True
    for i in tree.query(seg.union(dot)):
     geom,ls,nn,island=objects[i]
     if dot.intersects(geom) and (island or nn!=n) or l in ls and nn!=n and seg.intersects(geom):ok=False;break
    if ok and any(dot.intersects(a) or n!=nn and (dot.intersects(g) or ll==l and seg.intersects(g) or seg.intersects(a)) for a,g,nn,ll in added):ok=False
    if ok:q=(qx,qy);break
   if q:break
  if not q:continue
  t=k.PCB_TRACK(b);t.SetStart(V(xy));t.SetEnd(V(q));t.SetWidth(k.FromMM(w));t.SetLayer(l);t.SetNetCode(p.GetNetCode());t.SetUuid(uid('trace'+key));b.Add(t);v=k.PCB_VIA(b);v.SetPosition(V(q));v.SetViaType(k.VIATYPE_THROUGH);v.SetWidth(k.FromMM(.60));v.SetDrill(k.FromMM(.30));v.SetNetCode(p.GetNetCode());v.SetUuid(uid('via'+key));b.Add(v);added.append((Point(q).buffer(.30),LineString([xy,q]).buffer(w/2),n,l))
if lock:assert len(added)==len(lock)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(B),b);print('non-in-land 0.60 / 0.30 through-barrel fanouts',len(added))

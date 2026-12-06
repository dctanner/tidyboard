"""Restore qualified small-cell copper using exact95 coordinates on electrically local nets; only add missing strokes/barrels and sufficiently short real nudges between source and retained copper. Keep original width, test all actual foils. Do not heal split feedback/HS pairs via a generic autorouter."""
import json,sys,collections,math,hashlib,uuid
from pathlib import Path
from build import k,xy,V,N,Index,inside,S

def main(dst,out):
 b=k.LoadBoard(str(dst));s=k.LoadBoard(str(S));ls=list(b.GetEnabledLayers().CuStack());assert len(ls)==8;ix=Index(ls);by={N(t):t for t in b.GetTracks()};targets=collections.defaultdict(list);anchors=collections.defaultdict(list);groups={g.GetName():g for g in b.Groups()};denied=collections.Counter();used=collections.Counter();spurs=collections.Counter();skeys=set()
 for t in [*b.GetTracks(),*b.GetPads()]:ix.insert(t,None)
 for v in s.GetTracks():targets[v.GetNetname()].append(v)
 for f in s.GetFootprints():
  g=b.FindFootprintByReference(f.GetReference());ang=(g.GetOrientationDegrees()-f.GetOrientationDegrees())%360
  for n in set(p.GetNetname() for p in f.Pads() if p.GetNetname()):anchors[n].append((f,g,ang))
 def transform(t,f,g,ang):t.Rotate(f.GetPosition(),k.EDA_ANGLE(ang,k.DEGREES_T));t.Move(g.GetPosition()-f.GetPosition())
 def allowed(t):
  bb=t.GetBoundingBox();return all(inside(x/1e6,y/1e6,.25) for x in (bb.GetLeft(),bb.GetRight()) for y in (bb.GetTop(),bb.GetBottom())) and not ix.collision(t,None)
 layer={k.In2_Cu:k.In3_Cu,k.In3_Cu:k.In4_Cu,k.In4_Cu:k.In6_Cu}
 for n,ls0 in sorted(anchors.items()):
  if min((len(ls0),len(targets[n])))==0:continue
  if n.startswith(('USB','CTX','CRX','PCIE_','HDMI0_','SD_')):continue
  if len({round(j[2],4) for j in ls0})!=1:continue
  f,g,ang=next((l for l in ls0 if l[0].GetReference()=='U530'),ls0[0]);delta=[]
  for a,c,_ in ls0:
   temp=k.PCB_TRACK(b);temp.SetStart(a.GetPosition());transform(temp,f,g,ang);delta.append(math.dist(xy(c.GetPosition()),xy(temp.GetStart())))
  if max(delta)>.55:continue
  for src in sorted(targets[n],key=lambda t:(isinstance(t,k.PCB_VIA),N(t))):
   v=src.Duplicate();v.SetParent(b);v.SetUuid(src.m_Uuid);v.SetNetCode(b.FindNet(n).GetNetCode());vi=src.GetClass()=='PCB_VIA';
   if not vi:v.SetLayer(layer.get(src.GetLayer(),src.GetLayer()))
   transform(v,f,g,ang);existing=by.get(N(src));
   if existing:
    if vi:continue
    for method in ('GetStart','GetEnd'):
     a=getattr(existing,method)();c=getattr(v,method)();d=math.dist(xy(a),xy(c));
     key=(n,v.GetLayer(),v.GetWidth(),tuple(sorted([tuple(a),tuple(c)])))
     if d<.00001 or d>.55 or key in skeys:continue
     t=k.PCB_TRACK(b);t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'heal:'+N(src)+method))));t.SetStart(a);t.SetEnd(c);t.SetLayer(v.GetLayer());t.SetWidth(v.GetWidth());t.SetNetCode(v.GetNetCode());
     if allowed(t):b.Add(t);ix.insert(t,None);spurs[n]+=1;skeys.add(key)
    continue
   if not allowed(v):denied[n]+=1;continue
   if vi:
    p=v.GetPosition();hole=k.SHAPE_CIRCLE(p,v.GetDrillValue()//2)
    if any(k.SHAPE.Collide(hole,k.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2),451000) for t in b.GetTracks() if isinstance(t,k.PCB_VIA)) or any(k.SHAPE.Collide(hole,t.GetEffectiveHoleShape(),451000) for t in b.GetPads() if t.GetDrillSize().x):denied[n]+=1;continue
   b.Add(v);ix.insert(v,None);by[N(v)]=v
   if (sg:=src.GetParentGroup()) and sg.GetName() in groups:groups[sg.GetName()].AddItem(v)
   used[n]+=1
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b);out.write_text(json.dumps({'board_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'restored_strokes_vias_by_net':used,'submillimeter_patch_by_net':spurs,'rejected_interference_by_net':denied},indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))

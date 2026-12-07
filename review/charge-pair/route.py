"""Rework only the two top charger switches on a COPY of the parent PCB/sch.
Run with KiCad 10.0.8 env from repo root. Fixed parent hash; no default write.
All non-affected native barrels/layers/holes stay put. Preserve all net IDs.
"""
import sys,hashlib,uuid,math,itertools
from pathlib import Path
import pcbnew as k
import shapely as s
D=Path(sys.argv[1]).resolve(); H=Path('hardware/lowz-select').resolve();B=D/'tidyboard.kicad_pcb';assert D!=H and hashlib.sha256(B.read_bytes()).hexdigest()=='03f69d6187d06cda9abeff551627899f72d70b100fbc32ed4f797fd07813f0fe';b=k.LoadBoard(str(B));name='PowerPAK_1212_8S_GDS';fid='TidyJoined:'+name
V=lambda p:k.VECTOR2I(*[round(x*1e6) for x in p]);xy=lambda v:tuple(x/1e6 for x in v);uid=lambda v:k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'board:SiSS76LDN:'+v)))
def polygon(o):
 ps=o.GetEffectivePolygon(k.F_Cu);return s.union_all([s.Polygon([xy(z) for z in ps.COutline(i).CPoints()])for i in range(ps.OutlineCount())]);
def seg(a,z,w):return s.LineString([a,z]).buffer(w/2,quad_segs=24)
for r,center in [('Q101',(118.83237,170.20)),('Q102',(116.97712,161.72))]:
 old=b.FindFootprintByReference(r);g=old.GetParentGroup();nets={p.GetNumber():p.GetNetCode()for p in old.Pads() if p.GetNumber()};oldpads={tuple(p.GetPosition()) for p in old.Pads() if p.GetNumber()};gate=xy(old.FindPadByNumber('1').GetPosition());rot=old.GetOrientationDegrees();via={n:[]for n in ('2','3')}
 for t in list(b.GetTracks()):
  if isinstance(t,k.PCB_VIA) or t.GetLayer()!=k.F_Cu or not (set([tuple(t.GetStart()),tuple(t.GetEnd())])&oldpads):continue
  assert t.GetNetCode()in (nets['2'],nets['3']);
  for p in (t.GetStart(),t.GetEnd()):
   if tuple(p) not in oldpads:via['2' if t.GetNetCode()==nets['2'] else '3'].append(xy(p))
  tg=t.GetParentGroup();
  if tg:tg.RemoveItem(t)
  b.Remove(t);t.thisown=False
 f=k.FootprintLoad(str(H/'TidyJoined.pretty'),name);f.SetReference(r);f.SetValue('SiSS76LDN-T1-GE3');f.SetFPIDAsString(fid);f.SetUuid(old.m_Uuid);f.SetPath(old.GetPath());f.SetSheetname(old.GetSheetname());f.SetSheetfile(old.GetSheetfile());f.SetPosition(V(center));f.SetOrientationDegrees(rot);f.Reference().SetVisible(False);f.Value().SetVisible(False)
 if g:g.RemoveItem(old)
 b.Remove(old);old.thisown=False;b.Add(f)
 if g:g.AddItem(f)
 for i,p in enumerate(f.Pads()):
  p.SetUuid(uid(r+'p'+str(i)))
  if p.GetNumber():p.SetNetCode(nets[p.GetNumber()]);p.SetPinFunction({'1':'G','2':'D','3':'S'}[p.GetNumber()]);p.SetPinType('passive')
 for i,a in enumerate(f.GraphicalItems()):a.SetUuid(uid(r+'gfx'+str(i)))
 for i,a in enumerate(f.GetFields()):a.SetUuid(uid(r+'field'+str(i)))
 ob=[]
 for h in b.GetFootprints():
  for p in h.Pads():
   if p.IsOnLayer(k.F_Cu) and (p.GetPosition()-V(center)).EuclideanNorm()<11e6:ob.append((p.GetNetCode(),polygon(p)))
 for t in b.GetTracks():
  if isinstance(t,k.PCB_VIA):
   if (t.GetPosition()-V(center)).EuclideanNorm()<11e6:ob.append((t.GetNetCode(),s.Point(xy(t.GetPosition())).buffer(t.GetWidth(k.F_Cu)/2e6)))
  elif t.GetLayer()==k.F_Cu:
   a,z=xy(t.GetStart()),xy(t.GetEnd());v=seg(a,z,t.GetWidth()/1e6);
   if v.distance(s.Point(center))<10:ob.append((t.GetNetCode(),v))
 def add(a,z,w,n):
  if a==z:return
  q=k.PCB_TRACK(b);q.SetStart(V(a));q.SetEnd(V(z));q.SetLayer(k.F_Cu);q.SetWidth(round(w*1e6));q.SetNetCode(n);q.SetUuid(uid(repr((r,a,z,w))));b.Add(q);ob.append((n,seg(a,z,w)))
 gp=xy(f.FindPadByNumber('1').GetPosition());add(gate,gp,.25,nets['1']);
 for pin in ['3','2']:
  n=nets[pin];pads=[xy(p.GetPosition())for p in f.Pads()if p.GetNumber()==pin and (pin!='2' or p.GetSizeX()>1.6e6)];vv=sorted(set(via[pin]));assert len(vv)==10,(r,pin,vv)
  # Attach every retained stitching barrel on the front where clear; all remain connected inside.
  pts=pads+vv;connected={0};obstacles=s.union_all([q for nn,q in ob if nn!=n]);
  while len(connected)<len(pts):
   options=[]
   for i,j in itertools.product(connected,set(range(len(pts)))-connected):
    a,z=pts[i],pts[j];dist=math.dist(a,z)
    for w in ((.70,.45,.34) if pin=='3' and (i<len(pads) or j<len(pads)) else (1.1,.85,.70,.5,.34)):
     if seg(a,z,w).distance(obstacles)>=.201:options.append((dist/max(.5,w)**.45,i,j,w));break
   if not options:raise ValueError((r,pin,'no clear route',pts,[pts[j]for j in set(range(len(pts)))-connected]))
   _,i,j,w=min(options);add(pts[i],pts[j],w,n);connected.add(j)
 # Retag local drill processes by actual circular tool/numbered-land intersection, both sides.
 # Non-land holes retain tenting. Independent process_cam subsequently uses Excellons + X2, not this estimate.
 pts={gate,*via['2'],*via['3']};pads_by_net={}
 for h in b.GetFootprints():
  for p in h.Pads():
   if not p.GetNumber() or (p.GetPosition()-V(center)).EuclideanNorm()>12e6:continue
   for layer in (k.F_Cu,k.B_Cu):
    if not p.IsOnLayer(layer):continue
    ps=p.GetEffectivePolygon(layer);polys=[s.Polygon([xy(z) for z in ps.COutline(i).CPoints()]) for i in range(ps.OutlineCount())];pads_by_net.setdefault(p.GetNetCode(),[]).extend(polys)
 for v in b.GetTracks():
  if isinstance(v,k.PCB_VIA) and xy(v.GetPosition())in pts:
   hole=s.Point(xy(v.GetPosition())).buffer(v.GetDrillValue()/2e6,quad_segs=32);inside=any(q.intersection(hole).area>1e-6 for q in pads_by_net[v.GetNetCode()]);v.SetFillingMode(k.FILLING_MODE_FILLED if inside else k.FILLING_MODE_FROM_BOARD);v.SetCappingMode(k.CAPPING_MODE_CAPPED if inside else k.CAPPING_MODE_FROM_BOARD)
 print(r,center,rot,'G',gp,'via endpoints',via)
# Restore schematics only in this copy.
sch=D/'battery.kicad_sch';lines=sch.read_text().splitlines(True);count=0
for i,l in enumerate(lines):
 if any('(property "Reference" "'+r+'"' in l for r in ('Q101','Q102')):assert l.count('CSD18540Q5B')==1;lines[i]=l.replace('CSD18540Q5B','SiSS76LDN-T1-GE3').replace('TidyJoined:TI_Q5B_GDS',fid);count+=1
assert count==2;sch.write_text(''.join(lines));k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(B),b)

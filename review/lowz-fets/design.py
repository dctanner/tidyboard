"""Synthesize local ECO onto a *copy* of the pinned native project. Run from repository root with review/compact-bias/env.sh active; see README. Native IDs and pad centers are the anchors, not reference names alone. Do not apply script in place to original."""
import pcbnew as k, sys, uuid, math, itertools,json,hashlib,shutil,subprocess,collections
from pathlib import Path
sys.path.insert(0,'hardware/tidyboard/tools');from clearance import Index,pt,box,layers
src,out=map(Path,sys.argv[1:3]);assert src.resolve()!=out.resolve() and not out.exists();shutil.copytree(src,out)
bfile=out/'tidyboard.kicad_pcb';b=k.LoadBoard(str(bfile));assert b.GetCopperLayerCount()==6
refdir=Path('review/lowz-fets');MPN='CSD18540Q5B';fpname='TI_Q5B_GDS';oldfp='TidyJoined:TO-220-3_Vertical';newfp='TidyJoined:'+fpname
for n in ['TidyJoined.pretty/TI_Q5B_GDS.kicad_mod','mechanical/TI-Q5B.step']:shutil.copyfile(refdir/'assets'/Path(n).name,out/n)
rows={'Q101':('371d6230-4c7b-4063-affb-5d473e940904',118.8824,171.34),'Q102':('5d32e7d8-ba2a-4537-8144-6de262a7ed97',113.9271,160.785),'Q201':('6e1c0776-3b9d-48a1-a335-6e133f18a835',177.392,163.32),'Q202':('432a8794-680f-4660-ad0a-a321e8a08b42',177.392,155.65),'Q301':('94371db3-50cf-4a92-b771-aa715909111e',157.7415,151.715)}
xy=lambda p:tuple(v/1e6 for v in p);m=lambda x:round(x*1e6);ID=lambda tag:k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/lowz/q5b/'+str(tag))));F,B=k.F_Cu,k.B_Cu
sites={};logs=[];old={};keep=[];oldtracks=list(b.GetTracks());origsha=hashlib.sha256(bfile.read_bytes()).hexdigest()
sch=out/'battery.kicad_sch';lines=sch.read_text().splitlines(True)
for r,(uid,x,y) in rows.items():
 f=b.FindFootprintByReference(r);assert f.m_Uuid.AsString()==uid and f.GetValue()=='CSD18535KCS' and f.GetFPIDAsString()==oldfp and math.dist(xy(f.FindPadByNumber('2').GetPosition()),(x,y))<.005
 old[r]={p.GetNumber():(p.GetNetname(),xy(p.GetPosition()),p.GetPinFunction(),p.GetPinType()) for p in f.Pads()};sid=f.GetPath().AsString().split('/')[-1];idx=[i for i,s in enumerate(lines) if f'"{sid}"' in s and f'"Reference" "{r}"' in s];assert len(idx)==1;i=idx[0];assert 'CSD18535KCS' in lines[i] and oldfp in lines[i];lines[i]=lines[i].replace('CSD18535KCS',MPN).replace(oldfp,newfp);sites[r]=f;b.Remove(f);keep.append(f)
sch.write_text(''.join(lines));stubs={'217b62b0-5057-441d-b241-6210735fc3c3','74ed8353-6eb9-4737-abae-ca920abaca00','98257a9c-6fc9-4e55-9e88-88af59a4d00d'}
for t in oldtracks:
 if t.m_Uuid.AsString() in stubs:
  assert t.GetNetname()=='/battery/ID_GATE' and t.GetLayer()==k.In2_Cu;stubs.remove(t.m_Uuid.AsString());b.Remove(t);keep.append(t)
assert not stubs
# Q301's earlier 4.5-mm bar has a round terminal cap directly under the new gate; keep full width up to the last 0.56 mm then taper into the existing 1.75 mm source launch. Jog the two connected same-layer protected-drain segments, never switch their net.
jog={'7522f243-0f27-4ef3-8a2c-d323e22bceed','a3e4b10f-002d-436c-b229-0164f9d30159'}
for t in oldtracks:
 u=t.m_Uuid.AsString()
 if u in jog:
  assert t.GetNetname()=='+PACK_PROTECTED' and t.GetLayer()==k.In3_Cu;fn=t.SetStart if (t.GetStart()-pt((160.140003,154.500043))).EuclideanNorm()<2000 else t.SetEnd;assert min((e-pt((160.140003,154.500043))).EuclideanNorm() for e in [t.GetStart(),t.GetEnd()])<2000;fn(pt((158.75,155.6)));jog.remove(u)
 if u=='c8fb4c4a-d23d-5a07-b554-d666881e5f74':
  assert t.GetNetname()=='/battery/RUN' and t.GetWidth()==4500000 and math.dist(xy(t.GetEnd()),(158.19638,156.01133))<.002;z=t.Duplicate();z.SetUuid(ID('Q301 taper'));z.SetStart(pt((158.18,156.60)));z.SetWidth(m(3.45));t.SetEnd(z.GetStart());b.Add(z)
assert not jog;ix=Index(b);stats=collections.Counter();known=[]
def add(t,n,tag):
 t.SetUuid(ID(tag));t.SetNet(b.FindNet(n));b.Add(t);ix.insert(t);known.append(t)
def via(r,i,a,d,h,tag):
 n=old[r][i][0];t=k.PCB_VIA(b);t.SetPosition(pt(a));t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(m(d));t.SetDrill(m(h));t.SetFillingMode(k.FILLING_MODE_FILLED);t.SetCappingMode(k.CAPPING_MODE_CAPPED);t.SetFrontTentingMode(k.TENTING_MODE_TENTED);t.SetBackTentingMode(k.TENTING_MODE_TENTED);add(t,n,(r,i,tag,a));stats[r,i,'vias']+=1
for r in rows:
 for i,(n,a,*_) in old[r].items():
  if i!='1':via(r,i,a,.80,.40,'old barrel')
def clearshape(s,n,l,g=.205):
 bb=s.BBox();seen=set()
 for i,j in box(bb.GetLeft()/1e6-g,bb.GetTop()/1e6-g,bb.GetRight()/1e6+g,bb.GetBottom()/1e6+g):
  for other,o in ix.tiles[l,i,j]:
   if other==n or id(o) in seen:continue
   seen.add(id(o))
   if s.Collide(o,m(g)):return False
 return True
def track(r,i,a,c,w,l,tag):
 if a==c:return
 t=k.PCB_TRACK(b);t.SetStart(pt(a));t.SetEnd(pt(c));t.SetWidth(m(w));t.SetLayer(l);add(t,old[r][i][0],(r,i,tag,l,a,c));stats[r,i,'length_mm']+=math.dist(a,c)
def wire(r,i,start,end,l,widths):
 n=old[r][i][0];start=tuple(start);end=tuple(end)
 for w in widths:
  try:path=ix.path(n,l,w,start,end,.22,2)
  except ValueError:continue
  for a,c in zip(path,path[1:]):track(r,i,a,c,w,l,'fan')
  return w
 raise RuntimeError(('NO PATH',r,i,start,end,l))
placements={}
for r,pf in sites.items():
 fi=k.FootprintLoad(str((out/'TidyJoined.pretty').resolve()),fpname);assert fi;fi.SetFPID(k.LIB_ID('TidyJoined',fpname));fi.SetReference(r);fi.SetValue(MPN);fi.SetUuid(pf.m_Uuid);fi.SetPath(pf.GetPath());fi.SetSheetfile(pf.GetSheetfile());fi.SetSheetname(pf.GetSheetname());l=pf.GetLayer();fpads=[]
 b.Add(fi)
 if l==k.B_Cu:fi.Flip(fi.GetPosition(),k.FLIP_DIRECTION_TOP_BOTTOM)
 for j,p in enumerate(fi.Pads()):
  p.SetUuid(ID((r,'pad',j)));i=p.GetNumber()
  if i:n,a,fn,ty=old[r][i];p.SetNet(b.FindNet(n));p.SetPinFunction(fn);p.SetPinType(ty);fpads.append(p)
 for j,o in enumerate(fi.GraphicalItems()):o.SetUuid(ID((r,'graphic',j)))
 for j,o in enumerate(fi.GetFields()):o.SetUuid(ID((r,'field',j)))
 courtl=k.B_CrtYd if l==k.B_Cu else k.F_CrtYd;courts=[f.GetCourtyard(courtl) for f in b.GetFootprints() if f.GetReference()!=r and math.dist(xy(f.GetCenter()),old[r]['2'][1])<18];cx,cy=old[r]['2'][1]
 def pose(angle,x,y):fi.SetOrientationDegrees(angle);fi.SetPosition(pt((x,y)))
 # Offline placement: score direct, wide copper paths and displacement. Locked finalists below if passed.
 pinned=json.loads((refdir/'poses.json').read_text()) if (refdir/'poses.json').exists() else {}
 if r=='Q301':
  v=(160.14648,154.485);print('pre-gate',[(ll,ix.clear(old[r]['1'][0],ll,.60,v,v)) for ll in layers],flush=True)
 candidates=[(0,*pinned[r])] if r in pinned else sorted((math.hypot(dx,dy),rot,cx+dx*.25,cy+dy*.25) for dx,dy,rot in itertools.product(range(-24,25),range(-24,25),[0,90,180,-90]));best=None
 for dist,rot,x,y in candidates:
  if best and dist*.25>best[0]:break
  pose(rot,x,y);cr=fi.GetCourtyard(courtl)
  if any(cr.Collide(c,m(.02)) for c in courts):continue
  if any(not clearshape(p.GetEffectiveShape(l),p.GetNetname(),l) for p in fpads):continue
  def key(i):return min([p for p in fpads if p.GetNumber()==i and (i!='2' or p.GetSizeX()>1e6)],key=lambda p:math.dist(xy(p.GetPosition()),old[r][i][1]))
  score=.25*dist
  for i in old[r]:
   n,a,*_=old[r][i];c=xy(key(i).GetPosition());w=.22 if i=='1' else 1.1;seg=k.SHAPE_SEGMENT(pt(c),pt(a),m(w));ok=ix.clear(n,l,w,c,a) and not any(seg.Collide(p.GetEffectiveShape(l),m(.20)) for p in fpads if p.GetNumber()!=i);score+=math.dist(c,a)*(.04 if i=='1' else 1.0)+ (0 if ok or i=='1' else 5)
  z=(score,rot,x,y)
  if r=='Q301' and (best is None or z<best):
   # This crowded site needs a routable gate. Check with all other device lands as obstacles.
   n=old[r]['1'][0];q=xy(key('1').GetPosition());oldvia=(155.20626,151.14533);gateok=False
   for dx,dy in sorted(itertools.product(range(-8,9),repeat=2),key=lambda t:math.hypot(*t)):
    v=(q[0]+dx*.35,q[1]+dy*.35);seg=k.SHAPE_SEGMENT(pt(q),pt(v),m(.2))
    if any(seg.Collide(p.GetEffectiveShape(l),m(.20)) for p in fpads if p.GetNumber()!='1') or not ix.clear(n,l,.2,q,v) or not all(ix.clear(n,ll,.60,v,v) for ll in layers) or any(math.hypot(v[0]-x0,v[1]-y0)<rd+.15+.27 for x0,y0,rd in ix.holes):continue
    gateok=True;break
   if not gateok:continue
  if best is None or z<best:best=z
 assert best,(r,'no legal pose');_,rot,x,y=best;print('POSE',r,rot,x,y,flush=True);placements[r]=[rot,x,y];pose(rot,x,y);fi.Reference().SetPosition(pf.Reference().GetPosition());fi.Reference().SetTextAngle(pf.Reference().GetTextAngle());fi.Reference().SetTextSize(pf.Reference().GetTextSize());fi.Reference().SetTextThickness(pf.Reference().GetTextThickness());fi.Reference().SetVisible(pf.Reference().IsVisible());
 for p in fpads:ix.insert(p)
 # Explicitly tie three source lands with a wide spine. Notched drain is contiguous copper.
 ps=sorted([xy(p.GetPosition()) for p in fpads if p.GetNumber()=='3']);
 for a,c in zip(ps,ps[1:]):wire(r,'3',a,c,l,[1.1,.9,.7,.5]);
 for i in ['3','2','1']:
  p=next(p for p in fpads if p.GetNumber()==i and (i!='2' or p.GetSizeX()>1e6));choices=ps if i=='3' else [xy(p.GetPosition())];a=old[r][i][1];q=min(choices,key=lambda c:math.dist(c,a));
  if i=='1':
   n=old[r][i][0];route_layer=k.F_Cu if r=='Q201' else k.In2_Cu;done=False
   if r=='Q301':a=(155.20626,151.14533)
   for dx,dy in sorted(itertools.product(range(-19,20),repeat=2),key=lambda z:math.hypot(*z)):
    vv=(round(q[0]+dx*.25,6),round(q[1]+dy*.25,6));
    if any(math.hypot(vv[0]-x0,vv[1]-y0)<rd+.15+.27 for x0,y0,rd in ix.holes) or not all(ix.clear(n,ll,.6,vv,vv) for ll in layers):continue
    try:sp=ix.path(n,l,.2,q,vv,.20,2)
    except ValueError:continue
    for route_layer in ([k.In2_Cu,k.In3_Cu,k.B_Cu,k.In1_Cu,k.In4_Cu] if r=='Q301' else [route_layer]):
     try:ip=ix.path(n,route_layer,.2,vv,a,.20,5);break
     except ValueError:continue
    else:continue
    via(r,i,vv,.60,.30,'gate');
    for ll,pss in [(l,sp),(route_layer,ip)]:
     for aa,cc in zip(pss,pss[1:]):track(r,i,aa,cc,.2,ll,'gate')
    done=True;break
   if not done:
    k.SaveBoard(str(Path(sys.argv[3]).parent/'diagnostic.kicad_pcb'),b);print('GATE FAIL',q,a,'start',ix.clear(n,l,.20,q,q),flush=True)
   assert done,(r,'gate escape');logs.append((r,i,rot,x,y,q,a,.2,route_layer));continue
  try:
   w=wire(r,i,q,a,l,[2.1,1.75,1.4,1.1,.85,.65,.5]);route_layer=l
  except RuntimeError:
   # Vertical escape to another existing routing layer when own source bus / existing signals obstruct a face.
   esc=ix.viapos(old[r][i][0],q,l,(0,1),.60,.25 if i=='1' else .75,r=3);p0=esc[-1];via(r,i,p0,.60,.30,'escape');
   for aa,cc in zip(esc,esc[1:]):track(r,i,aa,cc,.25 if i=='1' else .75,l,'escape')
   gate_layer=k.F_Cu if r=='Q201' else k.In2_Cu
   for route_layer in ([gate_layer] if i=='1' else [k.In2_Cu,k.In3_Cu,B if l==F else F,k.In1_Cu,k.In4_Cu]):
    try:w=wire(r,i,p0,a,route_layer,[.25,.2] if i=='1' else [2.1,1.75,1.4,1.1,.85]);break
    except RuntimeError:continue
   else:raise
  logs.append((r,i,rot,x,y,q,a,w,route_layer))
 # distribute layer transfers from device paddle and source bus towards the old barrels and incoming planes/tracks.
 for i in ['2','3']:
  n,a,*_=old[r][i];target=[xy(p.GetPosition()) for p in fpads if p.GetNumber()==i and (i!='2' or p.GetSizeX()>1e6)];cen=target[len(target)//2];qty=0
  for da,db in sorted(itertools.product(range(-6,7),repeat=2),key=lambda z:math.hypot(*z)):
   q=(round((cen[0]+a[0])*.5+da*.7,6),round((cen[1]+a[1])*.5+db*.7,6));targ=min(target,key=lambda c:math.dist(c,q));h=.3;d=.6
   if math.dist(q,a)>4 or math.dist(q,targ)>4:continue
   if any(math.hypot(q[0]-x,q[1]-y)<rd+h/2+.27 for x,y,rd in ix.holes):continue
   if not all(ix.clear(n,ll,d,q,q,.21) for ll in layers) or not ix.clear(n,l,.7,targ,q):continue
   good=[ll for ll in layers if ll!=l and ix.clear(n,ll,1.0,q,a)];
   if not good:continue
   via(r,i,q,d,h,'power array');track(r,i,targ,q,.7,l,'array');
   for ll in good:track(r,i,a,q,1.0,ll,'spread')
   qty+=1
   if qty==9:break
  print('ARRAY',r,i,qty,flush=True)
# Q102 gate's old PTH also picked up a front-side Kelvin branch offset 0.32 mm from the native pad center.
n='/battery/AC_GATE';a=(113.60712,158.245);v=(113.40712,158.245);dst=old['Q102']['1'][1];assert all(ix.clear(n,ll,.60,v,v) for ll in layers);via('Q102','1',v,.60,.30,'gate second side');wire('Q102','1',v,a,F,[.2]);wire('Q102','1',v,dst,k.In2_Cu,[.2])
# Retain both connector instructions on the same face and at the original font size.
for t in b.GetDrawings():
 if not isinstance(t,k.PCB_TEXT):continue
 for desc,anchor,delta in [('J401 CHG 15V',(121.94038,174.69113),(3,3.5)),('J203 PROBES',(119.38739,161.10447),(-12,-13))]:
  if t.GetText().startswith(desc):assert math.dist(xy(t.GetPosition()),anchor)<.005;t.Rotate(t.GetPosition(),k.EDA_ANGLE(90,k.DEGREES_T));t.Move(pt(delta))
# Final independent plotted-land registration called out these off-land auxiliary barrel centers.
off=set(json.loads((refdir/'tented-exceptions.json').read_text()));
for t in known:
 if isinstance(t,k.PCB_VIA) and t.m_Uuid.AsString() in off:
  off.remove(t.m_Uuid.AsString());t.SetFillingMode(k.FILLING_MODE_FROM_BOARD);t.SetCappingMode(k.CAPPING_MODE_FROM_BOARD)
assert not off,('changed generated vias: repeat the CAM classification',off)
Path(sys.argv[3]).write_text(json.dumps({'source':origsha,'poses':placements,'launches':logs,'stats':{str(i):s for i,s in stats.items()}},indent=2)+'\n');b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(bfile),b)

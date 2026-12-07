"""Repair compact-specific collisions in transferred ground/VIN launch, divider defaults, remote pairs and C530. Run once from stage-1 native, using its DRC JSON."""
import sys,math,json,collections,csv
from pathlib import Path
import pcbnew as k
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from clearance import Index,layers,pt
B=Path(sys.argv[1]);b=k.LoadBoard(str(B));d=k.LoadBoard(str(R/'hardware/compact-power/tidyboard.kicad_pcb'));tuid=lambda t:t.m_Uuid.AsString();xy=lambda p:tuple(v/1e6 for v in p);alltracks=list(b.GetTracks()); uidmap={tuid(t):t for t in alltracks};F={f.GetReference():f for f in b.GetFootprints()}; report=json.loads(Path(sys.argv[2]).read_bytes());design={tuid(t) for t in d.GetTracks()}; flags={i['uuid'] for v in report['violations'] if v['type']!='lib_footprint_issues' for i in v['items']};gone=[]; requests=[]; senses={'SYS_SENSE_P','SYS_SENSE_N'}; badvia=[]; posmap={}; ps=lambda r,i:xy(F[r].FindPadByNumber(str(i)).GetPosition());
def rm(t):
 g=t.GetParentGroup()
 if g:g.RemoveItem(t)
 b.Remove(t);gone.append(t)
for r,delta in [('R504',(.85,.85)),('R505',(.45,-.05)),('R502',(-.20,.31)),('C530',(0,-.35))]:
 f=F[r];before={q.GetNumber():xy(q.GetPosition()) for q in f.Pads()};f.Move(pt(delta));posmap.update({(q.GetNetname(),before[q.GetNumber()]):xy(q.GetPosition()) for q in f.Pads()})
for t in alltracks:
 n=t.GetNetname();a,c=xy(t.GetStart()),xy(t.GetEnd());u=tuid(t)
 if n in senses:rm(t);continue
 if isinstance(t,k.PCB_VIA):
  if (u in flags and u in design and n in ('GND','+5V','BUCK_VIN') and (144<a[0]<157 or 141.75<a[0]<141.8)) or (n,a) in posmap:
   rm(t)
   if a!=(141.78,130.65189):badvia.append((t,a,posmap.get((n,a),a)))
 elif (n,a) in posmap or (n,c) in posmap:
  rm(t);requests.append((n,t.GetLayer(),t.GetWidth()/1e6,posmap.get((n,a),a),posmap.get((n,c),c)))
shifted_ends={}; moves={a for _,a,_ in badvia}
for t in list(b.GetTracks()):
 a,c=xy(t.GetStart()),xy(t.GetEnd());n=t.GetNetname()
 if not isinstance(t,k.PCB_VIA) and (a in moves or c in moves):rm(t);requests.append((n,t.GetLayer(),t.GetWidth()/1e6,a,c))
# Survey both pad polygons against actual retained copper and all same-side courtyards before choosing a local offset.
from clearance import box
remap={}
for ref in ('R504','R505','R502','C530'):
 f=F[ref];origin=xy(f.GetPosition());poses={q.GetNumber():xy(q.GetPosition()) for q in f.Pads()};b.Remove(f);ix=Index(b);l=f.GetLayer();others=[g.GetCourtyard(l).BBox() for g in b.GetFootprints() if g.GetReference()!='MODULE1' and g.GetLayer()==l and g.GetCourtyard(l).OutlineCount()];
 def fits():
  cy=f.GetCourtyard(l).BBox();cy.Inflate(65000)
  if any(cy.Intersects(ob) for ob in others):return False
  for q in f.Pads():
   sh=q.GetEffectiveShape(l);bb=sh.BBox();bb.Inflate(225000)
   for i,j in box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6):
    if any(n!=q.GetNetname() and sh.Collide(ob,220000) for n,ob in ix.tiles[l,i,j]):return False
  return True
 for i,j in sorted(((i,j) for i in range(-18,19) for j in range(-18,19)),key=lambda v:v[0]**2+v[1]**2):
  f.SetPosition(pt((origin[0]+i*.15,origin[1]+j*.15)))
  if fits():break
 else:raise ValueError(('no legal footprint',ref))
 b.Add(f); print('local fit',ref,xy(f.GetPosition()),flush=True);remap.update({(q.GetNetname(),poses[q.GetNumber()]):xy(q.GetPosition()) for q in f.Pads()})
ix=Index(b)
side=lambda z:k.B_Cu if z.IsOnLayer(k.B_Cu) else k.F_Cu
def wire(n,l,w,a,c,step=.12):
 if a==c:return
 pp=ix.path(n,l,w,a,c,step,5)
 for a0,c0 in zip(pp,pp[1:]):
  if a0==c0:continue
  t=k.PCB_TRACK(b);t.SetLayer(l);t.SetWidth(round(w*1e6));t.SetStart(pt(a0));t.SetEnd(pt(c0));b.Add(t);t.SetNet(b.FindNet(n));ix.insert(t)
def ok(n,q,d,h):return all(math.dist((x,y),q)>rad+h/2+.265 for x,y,rad in ix.holes) and all(ix.clear(n,l,d,q,q,.211) for l in layers)
for t,a,start in badvia:
 if a==(150.28,132.78689):
  # Pad 20 already runs through C503.1. Take the second independent inner-plane launch at the output reservoir instead of piercing C510 on the opposite face.
  start=ps('C503',1); requests=[(n0,L,w,start if aa==ps('U500',20) and bb==a else aa, start if bb==ps('U500',20) and aa==a else bb) for n0,L,w,aa,bb in requests]
 n=t.GetNetname();diam=t.GetWidth(k.F_Cu)/1e6;h=t.GetDrillValue()/1e6;opts=[];connected=[(v.GetLayer(),v.GetWidth()/1e6) for v in b.GetTracks() if v.GetNetname()==n and (v.GetStart()==pt(a) or v.GetEnd()==pt(a))];lands=[z for z in b.GetPads() if z.GetNetname()==n and z.HitTest(pt(start))]
 for i,j in sorted(((i,j) for i in range(-45,46) for j in range(-45,46)),key=lambda v:v[0]**2+v[1]**2):
  q=(start[0]+i*.10,start[1]+j*.10)
  if not ok(n,q,diam,h):continue
  if any(not ix.clear(n,l,w,a,q) for l,w in connected):continue
  if lands and not any(z.HitTest(pt(q)) or ix.clear(n,side(z),.32,xy(z.GetPosition()),q) for z in lands):continue
  if any((n0==n and a in (aa,bb) and L in (k.B_Cu,k.F_Cu) and not ix.clear(n,L,w,bb if aa==a else aa,q)) for n0,L,w,aa,bb in requests):continue
  break
 else:
  print('constraints',n,a,[(L,w,aa,bb) for n0,L,w,aa,bb in requests if n0==n and a in (aa,bb)],'lands',[(z.GetParentFootprint().GetReference(),z.GetNumber()) for z in lands], 'attached',connected,flush=True)
  if a==(150.28,132.78689):
   for x in range(148,156):
    q=(float(x),132.58689);print('debug',q,ok(n,q,diam,h),ix.clear(n,k.B_Cu,.35,(151.08,132.58689),q),[(net,sh.Format()[:80] if hasattr(sh,'Format') else str(sh)) for net,sh in ix.tiles[k.B_Cu,int(q[0]/4),int(q[1]/4)] if net!=n and sh.Collide(k.SHAPE_SEGMENT(pt((151.08,132.58689)),pt(q),350000),200000)][:6],flush=True)
  raise ValueError(('cannot relocate',a,n))
 print('stitch',n,a,'->',q,flush=True);t.SetPosition(pt(q));b.Add(t);t.SetNet(b.FindNet(n));ix.insert(t)
 shifted_ends[(n,a)]=q
 for l,w in set(connected):wire(n,l,w,a,q)
 if lands and not any(z.HitTest(pt(q)) for z in lands):wire(n,side(lands[0]),.32,xy(lands[0].GetPosition()),q)
for n,l,w,a,c in requests:
 a,c=remap.get((n,a),a),remap.get((n,c),c)
 a,c=shifted_ends.get((n,a),a),shifted_ends.get((n,c),c)
 if (141.78,130.65189) in (a,c):continue
 try:wire(n,l,w,a,c)
 except ValueError as e:print('OPEN',e,flush=True)
def escape(n,l,p0):
 pp=ix.viapos(n,p0,l,d=.52,w=.2,r=2.8);q=pp[-1];wire(n,l,.2,p0,q);t=k.PCB_VIA(b);t.SetPosition(pt(q));t.SetDrill(250000);t.SetWidth(520000);t.SetViaType(k.VIATYPE_THROUGH);b.Add(t);t.SetNet(b.FindNet(n));ix.insert(t);return q
escape('GND',k.B_Cu,ps('R505',2))
for n,seq,rr in [('SYS_SENSE_P',[('R504',2),('R500',1)],'R506'),('SYS_SENSE_N',[('U500',3),('R501',2),('R505',1)],'R507')]:
 layer=k.In2_Cu if rr=='R507' else k.In3_Cu; exits={}
 def breakout(aa):
  if aa not in exits:exits[aa]=escape(n,k.B_Cu,ps(*aa))
  return exits[aa]
 for aa,bb in zip(seq,seq[1:]):
  try:wire(n,k.B_Cu,.2,ps(*aa),ps(*bb))
  except ValueError:wire(n,layer,.20,breakout(aa),breakout(bb))
 a=breakout(seq[-1]);c=escape(n,k.F_Cu,ps(rr,2));wire(n,layer,.20,a,c,.24)
k.SaveBoard(str(B),b)

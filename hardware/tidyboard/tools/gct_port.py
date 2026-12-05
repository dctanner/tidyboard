"""GCT USB4081-03-A dual-SMT Gen2 right angle port. Install only via the joined rebuild.
Land dimensions: manufacturer USB4081 Rev A1, sheets 1-2. New frozen launch checked separately.
Never reuse the Xunpu B contacts as mechanical drills. SBU A8/B8 stay isolated.
"""
from pathlib import Path
import math,uuid,sys
import pcbnew as k
from sexpr import parse,save,load,kid,kids,prop,val,q
D=Path(__file__).resolve().parents[1]; P=D/'tidyboard.kicad_pcb';NAME='USB4081-03-A';fid='TidyJoined:'+NAME
V=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6));uid=lambda t:str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/gct4081/'+t))
def master():
 s='(footprint "USB4081-03-A" (version 20241229)(generator pcbnew)(layer "F.Cu")(descr "GCT USB4081-03-A, manufacturer Rev A1, 24 SMT contacts; 4 plated shield slots")(attr smd)'
 for name,v,lay,y in [('Reference','REF**','F.SilkS',-4),('Value',NAME,'F.Fab',-.1)]:s+=f'(property "{name}" "{v}" (at 0 {y})(layer "{lay}")(effects(font(size .7 .7)(thickness .12))))'
 def rect(l,x,y,X,Y,w):return f'(fp_rect(start {x} {y})(end {X} {Y})(stroke(width {w})(type default))(fill none)(layer "{l}"))'
 s+=rect('F.Fab',-4.47,-2.985,4.47,4.715,.10)+rect('F.CrtYd',-4.95,-3.25,4.95,4.97,.05)
 for i in range(1,13):
  for row,x,y in [('A',(i-7)*.5 if i<=6 else (i-6)*.5,-2.255),('B',2.75-(i-1)*.5,-.855)]:s+=f'(pad "{row}{i}" smd rect (at {x:.3f} {y})(size .30 .70)(layers "F.Cu" "F.Paste" "F.Mask"))'
 # Two unlabelled SMT mounting tails on drawing: no invented electrical pin assignments.
 for x in (-3.30,3.30):s+=f'(pad "" smd rect (at {x} -.855)(size .50 .70)(layers "F.Cu" "F.Paste" "F.Mask"))'
 for num,x,y in [(1,-4.32,-1.745),(2,-4.32,2.255),(3,4.32,2.255),(4,4.32,-1.745)]:s+=f'(pad "{num}" thru_hole oval(at {x} {y})(size 1.1 2.1)(drill oval .6 1.6)(layers "*.Cu" "*.Mask")(zone_connect 2))'
 s+='(model "${KIPRJMOD}/mechanical/USB4081-envelope.step"(offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0))))';body=parse(s)
 for num,a in enumerate(body):
  if isinstance(a,list)and a[0] in ('fp_line','pad','fp_rect','property'):a.append(['uuid',q(uid('master:'+str(num)))])
 path=D/'TidyJoined.pretty'/(NAME+'.kicad_mod');save(path,body);return path

def apply(b):
 master();fp=b.FindFootprintByReference('J611');assert fp.GetOrientationDegrees()==90 and fp.GetPosition()==V(172.86,100.602);g=fp.GetParentGroup();assert g;net={p.GetNumber():p.GetNetCode() for p in fp.Pads()};old={p.GetNumber():p.GetPosition() for p in fp.Pads()};tids={t.m_Uuid.AsString():t for t in b.GetTracks()};ends={n:[t for t in b.GetTracks() if min((t.GetStart()-a).EuclideanNorm(),(t.GetEnd()-a).EuclideanNorm())<=800 and t.GetNetCode()==net[n]]for n,a in old.items()};f=k.FootprintLoad(str(D/'TidyJoined.pretty'),NAME);f.SetReference('J611');f.SetValue(NAME);f.SetFPIDAsString(fid);f.SetUuid(fp.m_Uuid);f.SetPath(fp.GetPath());f.SetOrientationDegrees(90);f.SetPosition(V(173.345,100.832));f.Reference().SetVisible(False);f.Value().SetVisible(False)
 for p in f.Pads():
  if p.GetNumber():p.SetNetCode(net[p.GetNumber()]);p.SetUuid(fp.FindPadByNumber(p.GetNumber()).m_Uuid)
 g.RemoveItem(fp);b.Remove(fp);fp.thisown=False;b.Add(f);g.AddItem(f)
 for p in f.Pads():
  if p.GetNumber():p.SetNetCode(net[p.GetNumber()])
 for field,value in [('Manufacturer Part',NAME),('Manufacturer','Global Connector Technology'),('Supplier Part','C7469868'),('Supplier','LCSC'),('LCSC Part Name',NAME),('Datasheet','https://gct.co/files/drawings/usb4081.pdf')]:
  f.SetField(field,value);fld=f.GetFieldByName(field) if hasattr(f,'GetFieldByName') else next(t for t in f.GetFields() if t.GetName()==field);fld.SetVisible(False);fld.SetLayer(k.F_Fab)
 def route(n,l,w,points,tag):
  for i,(a,z)in enumerate(zip(points,points[1:])):
   if a==z:continue
   t=k.PCB_TRACK(b);t.SetUuid(k.KIID(uid(tag+str(i))));t.SetLayer(l);t.SetNetCode(net[n]);t.SetWidth(k.FromMM(w));t.SetStart(a);t.SetEnd(z);b.Add(t);g.AddItem(t)
 def via(n,a,diam=.4):
  t=k.PCB_VIA(b);t.SetPosition(a);t.SetWidth(k.FromMM(diam));t.SetDrill(k.FromMM(.20));t.SetViaType(k.VIATYPE_THROUGH);t.SetUuid(k.KIID(uid('transition:'+n)));t.SetNetCode(net[n]);b.Add(t);g.AddItem(t)
 def pad(n):return f.FindPadByNumber(n).GetPosition()
 def remove(t):
  if t.GetParentGroup():t.GetParentGroup().RemoveItem(t)
  b.Remove(t);t.thisown=False
 for i in (2,3,5,6,7,10,11):
  n='A'+str(i);a=old[n];z=pad(n);dy=z.y-a.y;w=ends[n][0].GetWidth()/1e6;route(n,k.F_Cu,w,[a,k.VECTOR2I(a.x+abs(dy),z.y),z],n+'tail')
 for ai,bi in [('A4','B9'),('A9','B4')]:
  for t in ends[ai]:remove(t)
  a=pad(ai);z=pad(bi);route(ai,k.F_Cu,.3,[a,k.VECTOR2I(a.x+450000,a.y),k.VECTOR2I(a.x+450000+abs(z.y-a.y),z.y),z],ai+'-power')
 for i in (2,3,4,5,6,7,9,10,11):
  n='B'+str(i);a=old[n];z=pad(n)+V({3:.12375,10:-.1165}.get(i,0),0);via(n,z);lst=ends[n];assert len(lst)==1,(n,len(lst));t=lst[0];a=min((t.GetStart(),t.GetEnd()),key=lambda v:(v-a).EuclideanNorm());l=t.GetLayer();w=min(t.GetWidth()/1e6,.30)
  # Keep all proven source SS copper; for exiting traces pointing back at the
  # new port, replace only the terminal straight (no stub or folded centerline).
  if i==5:
   for obj in list(tids.values()):
    if obj.GetNetname()=='OCC2' and obj.GetLayer()==k.In2_Cu and obj.m_Uuid.AsString() not in ('40dcbfc5-15d9-41b8-bef9-4fa3ca4f0158','e7b330f9-92e5-4eba-bb82-be1f1af3a452'):remove(obj)
  elif i in (10,11):
   ids=({'5210b10f-e332-46e1-beaa-bcbf00d99dae','1417cdca-6c37-4ca2-a6b0-875954da52a0','258dd7e1-3af9-4630-8614-311b54fd9ede','1ce65ad5-409c-4aa9-80b2-a510046abd91'} if i==10 else {'eb1f2c24-8e31-4f91-886b-00b7b1b46ab3','0fa21496-734c-4755-9518-a51be6fda206','bffced48-1e18-420d-8deb-e9fc6f6df3cf','b187e672-2a01-4413-a450-1b9a7594b71a'})
   for id in ids:assert tids[id].GetNetCode()==net[n];remove(tids[id])
   route(n,l,w,[V(172.912,102.455 if i==10 else 102.749),z],n+'short')
  else:route(n,l,w,[a,k.VECTOR2I(a.x+abs(z.y-a.y),z.y),z],n+'escape')
 from clearance import Index
 ix=Index(b);z=pad('B5');target=tuple(v/1e6 for v in z);check=ix.clear;ix.clear=lambda n,l,w,a,c:check(n,l,w,a,c,.12);pts=ix.path('OCC2',k.In2_Cu,.20,(165.022,105.682),target,.12,7);route('B5',k.In2_Cu,.20,[V(*p) for p in pts],'cc-new');return f

def schematic():
 p=D/'usb31.kicad_sch';sch=load(p);s=next(a for a in kids(sch,'symbol') if val(prop(a,'Reference')[2])=='J611');prop(s,'Value')[2]=q(NAME);prop(s,'Footprint')[2]=q(fid)
 for field,value in [('Manufacturer','Global Connector Technology'),('Manufacturer Part',NAME),('Supplier Part','C7469868'),('Datasheet','https://gct.co/files/drawings/usb4081.pdf'),('LCSC Part Name','USB4081-03-A')]:
  fld=[x for x in kids(s,'property')if val(x[1])==field]
  if fld:fld[0][2]=q(value)
 save(p,sch)
if __name__=='__main__':
 p=Path(sys.argv[1])if len(sys.argv)>1 else P;b=k.LoadBoard(str(p));apply(b);k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(p),b,True)
 if p==P:schematic()

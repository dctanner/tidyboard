"""Restore reference via distances at the J530 path, connecting BOTH reference foils in copper. Machine check final plots/practical hole clearances. Absolutely no DRC waiver."""
import math,uuid,sys,json
from pathlib import Path
import pcbnew as k
R=Path.cwd();sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from clearance import Index,pt,layers
B=R/'hardware/compact-first-bay/tidyboard.kicad_pcb';b=k.LoadBoard(str(B));ix=Index(b);f={t.m_Uuid.AsString():t for t in b.GetTracks()};xy=lambda p:(p.x/1e6,p.y/1e6);gnds=[z.GetFilledPolysList(l) for l in (k.In1_Cu,k.In4_Cu) for z in b.Zones() if z.GetNetname()=='GND' and z.IsOnLayer(l)];data=json.load(open(sys.argv[1]));pts=[];allp=list(b.GetPads());d=.56
for dir in ('P','N'):
 for r in sorted(data['transitions']['USB30_D_'+dir],key=lambda a:-a['mm']):
  a=tuple(r['xy']);n='GND';th=1.50 if dir=='P' else 1.7
  if r['mm']<=th or any(math.dist(p,a)<=th for p in pts):continue
  for _,i,j in sorted((i*i+j*j,i,j)for i in range(-17,18)for j in range(-17,18)if .78<=.10*math.hypot(i,j)<=th):
   q=(round(a[0]+.1*i,6),round(a[1]+.1*j,6));v=pt(q)
   if any(math.hypot(x-q[0],y-q[1])<h+.125+.47 for x,y,h in ix.holes):continue
   if any(p.HitTest(v,300000)for p in allp):continue
   if not all(ix.clear(n,l,d,q,q,.22)for l in layers):continue
   if sum(z.Contains(v) for z in gnds)<2:continue
   t=k.PCB_VIA(b);t.SetViaType(k.VIATYPE_THROUGH);t.SetWidth(560000);t.SetDrill(250000);t.SetPosition(v);t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'hybrid/usb30-return/'+r['via']))));t.SetNet(b.FindNet(n));b.Add(t);ix.insert(t);pts.append(q);print('return',r['via'],r['mm'],q,math.dist(q,a),flush=True);break
  else:print('No new eligible GND site',r['via'],flush=True)
assert pts
if '--apply' in sys.argv:
 k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)

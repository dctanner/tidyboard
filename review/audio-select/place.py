"""Place on inherited full board. Constrain real library pad/courtyard + opposite-side sound exit + mating travel."""
import os,math,json,xml.etree.ElementTree as ET,shapely.affinity as sa,csv
from geometry import *
from sites import boxes
A=Path(project);W=Path(os.environ['TMPDIR']).parent;b=k.LoadBoard(str(A.parent/'lowz-select'/'tidyboard.kicad_pcb'))
# Remove only these ends of the four existing J105 escape routes. All upstream routing retained.
ends={'GPIO18':['379d0960','74e12dd9','3f5e9ad7'],'GPIO19':['a95bc87b','eac8cc34'],'GPIO20':['fbd6fbf7','62cddbbc'],'GPIO21':['f9a9475d','09310f7c']};gone=[]
original_tracks=list(b.GetTracks())
for t in original_tracks:
 if t.m_Uuid.AsString()[:8] in ends.get(t.GetNetname(),[]):
  grp=t.GetParentGroup();grp.RemoveItem(t) if grp else None;gone.append(t.m_Uuid.AsString()[:8]);b.Remove(t)
assert set(gone)==set(sum(ends.values(),[]));netlist=ET.parse(W/'audio.xml');nodes={(n.attrib['ref'],n.attrib['pin']):(net.get('name'),n.get('pinfunction',''),n.get('pintype','')) for net in netlist.findall('.//nets/net') for n in net.findall('node')};
def setnet(p,ref):
 n,fn,pt=nodes[ref,p.GetNumber()];obj=b.FindNet(n)
 if not obj:obj=k.NETINFO_ITEM(b,n);b.Add(obj)
 p.SetNet(obj);p.SetPinFunction(fn);p.SetPinType(pt)
F={f.GetReference():f for f in b.GetFootprints()}
for p in F['J105'].Pads():
 if p.GetNetname() in mov:setnet(p,'J105')
reg=s.box(96,100,186.8,194);obs=copper(b,reg);shield=[x for x,n in boxes[0]];tree=s.STRtree(shield);court=[x for x,n in boxes[2]];ct=s.STRtree(court);block={l:s.STRtree([g for g,n in q]) for l,q in obs.items()};viaTree=s.STRtree([g for l,rows in copper(b,reg,True).items() for g,net in rows if l!='drill' and not net.startswith('FILL:')]);newc=[];newpads=[];poses={};owned=[];aux={};
for r in ['J1000','U1002','U1001','U1000','C1003','C1004','FB1000','FB1001','C1005','C1006','C1000','C1001','C1002','R1004','R1005','R1001','R1000','R1002','R1003','R1006','R1007','U1003','U1004','U1005','C1007','C1008','C1009','C1010','R1008','R1009']:
 p=parts[r];lib,n=p['fp'].split(':');f=k.FootprintLoad(os.environ['KICAD10_FOOTPRINT_DIR']+'/'+lib+'.pretty',n);f.SetFPID(k.LIB_ID(lib,n));f.SetUuid(k.KIID(uid('fp'+r)));f.SetReference(r);f.SetValue(p['val']);f.SetPath(k.KIID_PATH('/'+sheetid+'/'+uid(r)));f.SetSheetname('Audio');f.SetSheetfile('audio.kicad_sch');f.SetDNP(p['dnp']);f.Reference().SetVisible(False);f.Value().SetVisible(False);x,y,angle=p['seed'];b.Add(f);f.Flip(vec((0,0)),k.FLIP_DIRECTION_TOP_BOTTOM);angle=-angle if r=='J1000' else angle
 if r=='U1000' or r in ('C1000','R1000','R1001','R1002','R1003'):y+=22
 elif r not in ('U1001','C1001','C1002','R1004','R1005'):y+=14
 if r in ('C1003','C1004','R1006','R1007','FB1000','FB1001','C1005','C1006') and 'U1002' in poses:x+=poses['U1002'][0]-106;y+=poses['U1002'][1]-151
 if r in ('C1001','C1002','R1004','R1005'):x+=poses['U1001'][0]-110;y+=poses['U1001'][1]-158
 if r in ('C1000','R1000','R1001','R1002','R1003'):x+=poses['U1000'][0]-108;y+=poses['U1000'][1]-145
 x+=4;y+=11
 # Dependents already follow the solved parent location.
 if r not in ('U1000','U1001','U1002','J1000'):x-=4;y-=11
 if r=='J1000' and os.getenv('ALT','')=='cluster':x,y=112,172
 if r=='J1000' and os.getenv('ALT')=='east':x,y,angle=183.25,170.5,-90
 if r in ('U1000','U1001','U1002'):
  x=poses['J1000'][0]+{'U1000':8,'U1001':12,'U1002':5}[r];y=poses['J1000'][1]+{'U1000':-5,'U1001':-7,'U1002':0}[r]
  if os.getenv('ALT','')=='cluster' and r!='U1002':x,y=poses['U1002'][0]+(4 if r=='U1000' else 7),poses['U1002'][1]-(3 if r=='U1000' else 1)
 if os.getenv('ALT')=='east' and r in ('R1003','R1004','R1005','FB1000','FB1001'):
  x,y,angle={'R1003':(169.8,190.0,90),'R1004':(185.55,166.25,-90),'R1005':(185.6,168.35,90),'FB1000':(180.2,177.3,180),'FB1001':(180.2,175.5,180)}[r]
 if os.getenv('ALT')=='east' and r in ('U1000','U1001','U1002'):
  x,y={'U1000':(174.5,187),'U1001':(181.5,169.5),'U1002':(178.75,173.5)}[r]
 if r in ('U1003','U1004','U1005','C1007','C1008','C1009','C1010','R1008','R1009'):
  group={'C1007':'U1003','C1008':'U1003','C1009':'U1004','C1010':'U1005','R1008':'U1005','R1009':'U1005'}.get(r);x,y,angle=p['seed'];
  if group:x+=poses[group][0]-parts[group]['seed'][0];y+=poses[group][1]-parts[group]['seed'][1]
 if os.getenv('ACCESS'):
  exact={'U1001':(183.25,185),'U1003':(171.75,183.5),'U1004':(178,185),'U1005':(181.5,183),'FB1000':(180.2,177.3),'FB1001':(180.2,175.5)}
  if r in exact:x,y=exact[r]
  if r in ('R1004','R1005'):x,y=poses['U1001'][0]-2,poses['U1001'][1]-(3 if r=='R1004' else 4.75)
 choices=[]
 for a in ([angle] if r=='J1000' else [angle,angle+180,angle+90,angle-90]):
  f.SetOrientationDegrees(a);g=s.union_all(list(polys(f.GetCourtyard(k.B_CrtYd))));pads=s.union_all([g for pp in f.Pads() for g in polys(pp.GetEffectivePolygon(2))]);hole=next((xy(z.GetPosition()) for z in f.Pads() if not z.GetNumber()),None);pins=[s.Point(xy(z.GetPosition())) for z in f.Pads() if z.GetNumber()];choices.append((a,g,pads,hole,pins));
 best=None
 for _,i,j in sorted((i*i+j*j,i,j) for i in range(-80,161 if r.startswith(('J','U')) else 61) for j in range(-120 if r.startswith(('J','U')) else -60,121 if r.startswith(('J','U')) else 61)):
  xx,yy=round((x+i*.25)*4)/4,round((y+j*.25)*4)/4
  for a,crt,pad,h,pins in choices:
   cg=sa.translate(crt,xx,yy);pg=sa.translate(pad,xx,yy);bounds=cg.bounds
   if bounds[0]<97.5 or bounds[3]>193.3 or bounds[2]>186.0 or bounds[1]<100.6:continue
   if len(ct.query(cg,predicate='dwithin',distance=.08)) or any(cg.distance(g)<.08 for g in newc):continue
   if len(block[2].query(pg,predicate='dwithin',distance=.23)) or any(pg.distance(g)<.23 for g in newpads):continue
   if r=='J1000':
    travel=(s.box(xx+.5,yy-2.55,xx+12,yy+2.55) if a==-90 else s.box(max(96.9,xx-12),yy-2.55,xx-.5,yy+2.55))
    if len(ct.query(travel,predicate='intersects')):continue
   if r!='J1000' and travel.intersects(cg):continue
   if os.getenv('ALT')=='east' and r in ('U1000','U1001','U1002') and len(block[2].query(cg,predicate='dwithin',distance=.35)):continue
   if r=='U1000' and os.getenv('ALT')=='east' and a not in (90,-90):continue
   if os.getenv('ACCESS') and r not in ('J1000','U1000','U1002','C1003','C1004','C1000','R1000','R1001','R1002','R1003','R1006','R1007','FB1000','FB1001'):
    if any(len(viaTree.query(s.Point(xx+z.x,yy+z.y),predicate='dwithin',distance=.415)) for z in pins):continue
   if h:
    port=s.Point(h[0]+xx,h[1]+yy)
    if len(tree.query(port,predicate='dwithin',distance=1.6)) or any(len(block[l].query(port,predicate='dwithin',distance=.9)) for l in ls):continue
   best=(xx,yy,a,cg,pg);break
  if best:break
 assert best,r;x,y,a,cg,pg=best;poses[r]=[x,y,a];newc.append(cg);newpads.append(pg);f.SetOrientationDegrees(a);f.SetPosition(vec((x,y)));owned.append(f)
 for z in f.Pads():
  if z.GetNumber():setnet(z,r)
 print(r,poses[r],flush=True)
 if r=='U1001':aux['port']=xy(next(z for z in f.Pads() if not z.GetNumber()).GetPosition())
# Edge-registered all-foil/copper-fill/no-track/no-via exclusion INSIDE the footprint's intentional GND annulus. Rear free access reserved out to 1.6mm.
for name,mask,radius in [('MEMS acoustic aperture - all foil',ls,.465),('MEMS front acoustic gasket - no parts or wiring',[0],1.6)]:
 z=k.ZONE(b);z.SetUuid(k.KIID(uid(name)));z.SetIsRuleArea(True);z.SetZoneName(name);z.SetDoNotAllowTracks(True);z.SetDoNotAllowVias(True);z.SetDoNotAllowZoneFills(True);z.SetDoNotAllowPads(False);z.SetDoNotAllowFootprints(len(mask)==1);ss=k.LSET();[ss.AddLayer(l) for l in mask];z.SetLayerSet(ss);o=z.Outline();o.NewOutline();cx,cy=aux['port'];
 for i in range(48):o.Append(vec((cx+radius*math.cos(i*math.tau/48),cy+radius*math.sin(i*math.tau/48))))
 b.Add(z)
json.dump(dict(placements=poses,port=aux['port'],court_sum_mm2=sum(g.area for g in newc),union_bounds=s.union_all(newc).bounds),open(W/'placed.json','w'),indent=2);k.SaveBoard(str(A/'tidyboard.kicad_pcb'),b)

#!/usr/bin/python3
"""Module-first independent placement/routing trial. Never fab data. Run from repo root with KiCad10 python."""
from pathlib import Path
import math,re,sys,uuid,csv,json,hashlib,shutil,os
import gc,traceback
# Avoid SWIG ownership teardown of removed KiCad board items in a batch interpreter.
gc.disable()
def fail(t,v,tb):traceback.print_exception(t,v,tb);sys.stderr.flush();os._exit(1)
sys.excepthook=fail
import numpy as np
import pcbnew as k
from shapely.geometry import Polygon,box
R=Path.cwd(); D=R/'exploration/eight-core'; trial=os.environ.get('CORE_TRIAL','core-work');assert re.fullmatch('core-work(?:-75x94|-84x84|-rebuild)?',trial);O=R/'.git'/trial; O.mkdir(exist_ok=True)
A=R/'hardware/exact95'; S=A/'tidyboard.kicad_pcb'; assert hashlib.sha256(S.read_bytes()).hexdigest()=='02330efa21136f02870e7faeba9f40fe3d5c5bf420d3c9717f33f4469f8579d7'
sys.path.insert(0,str(R/'hardware/tidyboard/tools')); from fit_paths import project,BODIES,NAMES
V=lambda x,y:k.VECTOR2I(round(x*1e6),round(y*1e6)); mm=lambda p:np.array([p.x,p.y])/1e6
uid=lambda s:k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'eight-core/1/'+s)))
W,H=map(float,sys.argv[1:3]) if len(sys.argv)>2 else (82.,86.); assert W*H<=7125 and W*H-(4-math.pi)*2.5**2<=7120.967
x0=y0=100.; X=100+W; Y=100+H; src=S.read_text(); extra='\n\t\t(12 "In5.Cu" signal "Power distribution")\n\t\t(14 "In6.Cu" signal "Bottom reference")';src=src.replace('\n\t\t(2 "B.Cu"',extra+'\n\t\t(2 "B.Cu"',1)
# Custom engineering stack; named trial, NOT an approved supplier order code. Nominal foil to foil.
stack=D/'stack.json'; spec=json.loads(stack.read_text()); assert len(spec['dielectric_mm'])==7 and len(spec['copper_mm'])==8
ls=['F.Cu',*[f'In{i}.Cu' for i in range(1,7)],'B.Cu']; spans=[]
for i,l in enumerate(ls):
 spans.append(f'\t\t\t(layer "{l}" (type "copper") (thickness {spec["copper_mm"][i]}))')
 if i<7:spans.append(f'\t\t\t(layer "dielectric {i+1}" (type "'+('prepreg' if i%2==0 else 'core')+f'") (thickness {spec["dielectric_mm"][i]}) (material "FR4") (epsilon_r {spec["dk"][i]}) (loss_tangent 0.02))')
src=re.sub(r'(?ms)^\t\t\t\(layer "F.Cu".*?(?=^\t\t\t\(layer "B.Mask")','\n'.join(spans)+'\n',src,count=1); pr=O/'project'; shutil.copytree(A,pr,dirs_exist_ok=True); P=pr/S.name
for dep in ('carrier','outputs','usb-argo','guard','battery','servo'):
 if not (O/dep).exists():(O/dep).symlink_to(R/'hardware'/dep,target_is_directory=True)
P.write_text(src); b=k.LoadBoard(str(P));assert b.GetCopperLayerCount()==8
F={f.GetReference():f for f in b.GetFootprints()}; old={r:mm(f.GetPosition()) for r,f in F.items()}; ang={r:f.GetOrientationDegrees() for r,f in F.items()}; nd=len(F);pos={};bands={}; occ={0:[],1:[]};core=set();issues=[]
# Actual source four hole pattern and two 100-contact sockets get same rigid motion. B-side parts in this region are allowed ONLY at source positions relative to CM5.
base=np.array([119.75,128.444]); ctr=np.array([128.444,137.]); rot=lambda p,a:np.array([[round(math.cos(math.radians(a)),12),round(math.sin(math.radians(a)),12)],[-round(math.sin(math.radians(a)),12),round(math.cos(math.radians(a)),12)]])@p
corexy=lambda p:ctr+rot(p-base,90)
def bb(o):return np.array([o.GetLeft(),o.GetTop(),o.GetRight(),o.GetBottom()])/1e6
def shape(r):
 f=F[r]; g=bb(f.GetBoundingBox(False,False)); fl=int(f.IsFlipped()); pads=[bb(p.GetBoundingBox()) for p in f.Pads() if p.GetDrillSize().x>0];
 if r in NAMES:
  x,y,X,Y,*_=BODIES[NAMES[r]];v=np.array([project(f,*q) for q in [(x,y),(X,y),(X,Y),(x,Y)]]);g=np.r_[np.minimum(g[:2],v.min(0)),np.maximum(g[2:],v.max(0))]
 pad=.28 if r not in ['J202','J203','J401','J800','J105'] else 1.05; regions=[(fl,g+[-pad,-pad,pad,pad])];regions+= [(1-fl,p+[-.55,-.55,.55,.55]) for p in pads];return regions

def pose(r,p,a):
 f=F[r]; f.SetOrientationDegrees(a);f.SetPosition(V(*p))
def place(r,p,a,tag,search=False):
 fl=F[r].IsFlipped(); choices=[]
 for da in ((0,90,180,270) if search else (0,)):
  pose(r,p,a+da);reg=shape(r); offsets=[(s,g-np.tile(p,2)) for s,g in reg];
  if search:
   xx,yy=np.meshgrid(np.arange(100.75,X-.5,.75),np.arange(100.75,Y-.5,.75));xx,yy=np.r_[p[0],xx.ravel()],np.r_[p[1],yy.ravel()];v=np.ones(len(xx),dtype=bool)
  else:xx,yy=np.array([p[0]]),np.array([p[1]]);v=np.ones(1,dtype=bool)
  for side,(l,t,h,j) in offsets:
   v&=(xx+l>=100)&(xx+h<=X)&(yy+t>=100)&(yy+j<=Y)
   for who,(L,T,B,J) in occ[side]:
    if who=='MODULE1' and r in core or r=='MODULE1' and who in core:continue
    v&=~((xx+l<B)&(xx+h>L)&(yy+t<J)&(yy+j>T))
  if v.any():
   score=(xx-p[0])**2+(yy-p[1])**2+da/180;score[~v]=1e20;i=score.argmin();choices.append((float(score[i]),float(xx[i]),float(yy[i]),a+da));
  if not search:break
  if choices and choices[-1][0]==0:break
 if not choices:
  if search:raise ValueError('no fit '+r)
  issues.append(r);q=np.array(p);oa=a
 else:_,x,y,oa=min(choices);q=np.array([x,y]);
 pose(r,q,oa);pos[r]=(q,oa);bands[r]=tag
 for side,g in shape(r):occ[side].append((r,g))
def anchor(r,x,y,a):place(r,np.array([x,y]),a,'edge/post')
# Mated exits and reaction points before power parts. Anchor points are mouth datums, not shifts of connector bboxes.
for r in ['MODULE1','CN1','CN2','J101','J104','J611']:
 core.add(r);place(r,corexy(old[r]),ang[r]+90,'module')
for r,x,y,a in [('J530',135,Y-3.675,0),('J610',120,105.0815,180),('HDMI1',104.914,Y-13,-90),('J201',X-14,Y-16.35,180),('H1',105,160.9,0),('H2',145,Y-5,0),('H3',X-5,Y-6,0),('H4',110,105.5,0),('J102',144,103.2,180),('J103',X-3.7,133,90)]:anchor(r,x,y,a)
# Reserve bottom-side insertion corridors for the PCIe flex and removable card, and local post tools on both sides.
for r in ('J101','J104'):
 f=F[r]; y=3.70 if r=='J101' else 2.3075;w=9.57 if r=='J101' else 13.4;d=39 if r=='J101' else 25; c=np.array([project(f,xx,yy) for xx in [-w/2,w/2] for yy in [y+.6,y+d]]);occ[1].append(('sweep '+r,np.r_[c.min(0),c.max(0)]))
for r in ['H1','H2','H3','H4']:
 p=pos[r][0];g=np.r_[p-4,p+4];occ[0].append(('tool',g));occ[1].append(('tool',g))
# Keep native PCIe + SuperSpeed escape/CM5 mating section. No new under-module parts with unknown height.
for r in sorted(F):
 if r in pos:continue
 x,y=old[r];n=int(''.join(filter(str.isdigit,r)) or '0');
 if x<=141 and 100<y<152 and (n<100 or 600<=n<=605 or 800<=n<=804 or r=='J105'):
  core.add(r);place(r,corexy(old[r]),ang[r]+90,'module')
# Split large former BMS/charge/guard boxes. Major heat/load pieces are individual anchors, not transformable contiguous vendor cells.
primary={'SW900':(X-10,125,180),'U500':(144,Y-16,-90),'F201':(X-21,Y-24,90),'R201':(X-12,Y-24,-90),'Q201':(X-9,Y-31,180),'Q202':(X-9,Y-39,180),'K301':(X-24,Y-42,180),'Q301':(X-8,112,90),'Q101':(126,108,90),'Q102':(135,108,90),'J401':(142,113,180),'U101':(131,113,90),'U510':(114,Y-14,90),'U201':(X-34,Y-31,180),'J800':(121,Y-6,0),'J202':(X-31,108,0),'J203':(X-13,105,0),'U905':(118,Y-17,-90),'Q900':(X-18,Y-40,90),'U902':(X-10,120,90),'U903':(X-12,135,90),'U900':(X-6,145,90),'C911':(127,Y-18,-90),'J301':(X-14,120,0)}
for r in ['C911','SW900','K301','J301','F201','U500','Q201','Q202','Q101','Q102','Q301','J401','J202','J203','J800',*[v for v in primary if v not in ('SW900','J301','K301','F201','U500','Q201','Q202','Q101','Q102','Q301','J401','J202','J203','J800','C911')]]:
 x,y,a=primary[r];place(r,np.array([x,y]),a,'individual power',True)
# New target anchors referenced to circuit neighborhood, independently legalized in XY and both shared drill projections.
def neighborhood(r):
 n=int(''.join(filter(str.isdigit,r)) or '0')
 if 101<=n<=120:return 'U101'
 if n in [201,202,203,204,205,215,216] and r.startswith('R'):return 'Q201'
 if 201<=n<=216:return 'U201'
 if 301<=n<=305:return 'Q301'
 if 500<=n<=502:return 'U500'
 if 510<=n<=529 or n in [630,631]:return 'U510'
 if 530<=n<=554:return 'J530'
 if n in (6,7):return 'J610'
 if 800<=n<=804:return 'J800'
 if 900<=n<=922:
  if r in ['C900','Q901','R900','R901','TP900','TP901','TP902']:return 'Q900'
  if old[r][0]>165:return 'U905'
  if old[r][0]>136:return 'U902'
  return 'U903'
 return 'J611'
for r in sorted(F.keys()-pos.keys(),key=lambda r:(-np.prod(bb(F[r].GetBoundingBox(False,False))[2:]-bb(F[r].GetBoundingBox(False,False))[:2]),r)):
 a=neighborhood(r);da=pos[a][1]-ang[a];target=pos[a][0]+rot(old[r]-old[a],da)*(.80 if a in ['U201','U101','U902','U903'] else 1.);place(r,target,ang[r]+da,'repack '+a,True)
assert len(pos)==nd
# Only micro-escapes/paths with surviving endpoints and a shared rigid transform can be retained. Source arcs are never chorded.
tf={r:(round((a-ang[r])%360,5),*np.round(p-rot(old[r],a-ang[r]),6)) for r,(p,a) in pos.items()};coretf=tf['CN1']; pins={};
for r,f in F.items():
 for p in f.Pads():
  n=p.GetNetname(); T=tf[r]; xy=rot(mm(p.GetPosition())-np.array(T[1:]),-T[0]);pins.setdefault(n,[]).append((r,xy))
ret={};via_count=0
for t in list(b.GetTracks()):
 n=t.GetNetname(); matches=pins.get(n,[]);u,v=map(mm,[t.GetStart(),t.GetEnd()]);T=None
 if matches and all(tf[r]==tf[matches[0][0]] for r,_ in matches):T=tf[matches[0][0]]
 else:
  for r,xy in matches:
   if max(np.linalg.norm(u-xy),np.linalg.norm(v-xy))<1.45:T=tf[r];break
 if T:
  q=np.array([rot(u,T[0])+T[1:],rot(v,T[0])+T[1:]]); T=T if (q.min(0)>100.7).all() and (q.max(0)<[X-.7,Y-.7]).all() else None
 if not T:b.Remove(t);t.thisown=False;continue
 t.Rotate(V(0,0),k.EDA_ANGLE(T[0],k.DEGREES_T));t.Move(V(*T[1:]));ret[n]=ret.get(n,0)+1
for z in list(b.Zones()):b.Remove(z);z.thisown=False
for g in list(b.GetDrawings()):b.Remove(g);g.thisown=False
# Restore true native arcs and tangent lines, instead of visual fillet graphics or a clipped edge.
rr=2.5; corners=[(100+rr,100+rr,180,270),(X-rr,100+rr,270,360),(X-rr,Y-rr,0,90),(100+rr,Y-rr,90,180)];ar=[]
for x,y,s,e in corners:ar.append([V(x+rr*math.cos(math.radians(a)),y+rr*math.sin(math.radians(a))) for a in (s,(s+e)/2,e)])
for i,(s,m,e) in enumerate(ar):
 for typ in [0,1]:
  g=k.PCB_SHAPE(b);g.SetShape(k.SHAPE_T_ARC if typ else k.SHAPE_T_SEGMENT);g.SetLayer(k.Edge_Cuts);g.SetWidth(k.FromMM(.05));g.SetUuid(uid(f'profile/{i}/{typ}'))
  if typ:g.SetArcGeometry(s,m,e)
  else:g.SetStart(e);g.SetEnd(ar[(i+1)%4][0]);
  b.Add(g)
# Ground reference layers and a dedicated feed plane: native artwork, not layer-count metadata. In5 +5V flanked by return sheets In4/In6. In2 reserved separate pack trunks.
def pour(l,n,name):
 z=k.ZONE(b);z.SetLayer(l);z.SetNetCode(b.FindNet(n).GetNetCode());z.SetZoneName(name);z.SetUuid(uid(name));z.SetLocalClearance(k.FromMM(.25));z.SetMinThickness(k.FromMM(.2));z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.Outline().NewOutline()
 for x,y in [(100,100),(X,100),(X,Y),(100,Y)]:z.Outline().Append(V(x,y))
 b.Add(z)
for l,n in [(k.In1_Cu,'GND'),(k.In4_Cu,'GND'),(k.In5_Cu,'+5V'),(k.In6_Cu,'GND')]:pour(l,n,'CORE8 '+str(l)+' '+n)
# Positive and return terminate at actual fitted connector and fuse/shunt lands. Do NOT join raw negative to chassis/regulated GND.
new=[]
def line(n,l,w,p,q,key):
 if np.linalg.norm(p-q)<.00001:return
 t=k.PCB_TRACK(b);t.SetNetCode(b.FindNet(n).GetNetCode());t.SetLayer(l);t.SetWidth(k.FromMM(w));t.SetStart(V(*p));t.SetEnd(V(*q));t.SetUuid(uid(key));b.Add(t);new.append([key,n,k.LayerName(l),w,list(p),list(q)])
def point(r,num):return F[r].FindPadByNumber(str(num))
def pair(r1,num,r2,num2,l,w):
 a=point(r1,num);c=point(r2,num2);n=a.GetNetname();assert n==c.GetNetname(),(n,c.GetNetname());p=mm(a.GetPosition());q=mm(c.GetPosition());d=q-p;m=p+np.sign(d)*min(abs(d));key=r1+str(num)+'-'+r2+str(num2);line(n,l,w,p,m,key+'a');line(n,l,w,m,q,key+'b')
for r in ['J201','F201','R201','Q201','Q202','U500','C501']:
 print(r,[(p.GetNumber(),p.GetNetname(),list(mm(p.GetPosition()))) for p in F[r].Pads()]);
for j,ref in [(2,'F201'),(1,'R201')]:
 p=next(p for p in F[ref].Pads() if p.GetNetname()==point('J201',j).GetNetname());pair('J201',j,ref,p.GetNumber(),k.F_Cu,2.0 if j==1 else 2.4)
# C501 GND reverse pad is fed by a back escape to the L7 reference, not a diagonal through +5V.
for n in ('+5V',):
 a=next(p for p in F['U500'].Pads() if p.GetNetname()==n);c=next(p for p in F['C501'].Pads() if p.GetNetname()==n);pair('U500',a.GetNumber(),'C501',c.GetNumber(),k.B_Cu,.80)
p=point('C501',2);v=mm(p.GetPosition())+np.array([1.85,0]);line('GND',k.B_Cu,.8,mm(p.GetPosition()),v,'C501-ground');
for i,dy in enumerate([-.40,.40]):
 q=v+np.array([0,dy]);line('GND',k.B_Cu,.6,v,q,'C501-fan'+str(i));t=k.PCB_VIA(b);t.SetViaType(k.VIATYPE_THROUGH);t.SetPosition(V(*q));t.SetWidth(k.FromMM(.60));t.SetDrill(k.FromMM(.30));t.SetNetCode(p.GetNetCode());t.SetUuid(uid('C501-via'+str(i)));b.Add(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(P),b);outline=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(outline,False) and outline.OutlineCount()==1;chain=outline.Outline(0);g=Polygon([mm(chain.CPoint(i)) for i in range(chain.PointCount())]);assert g.area<=7120.967
rep={'status':'UNVERIFIED PARTIAL ROUTE / DO NOT BUILD','stack':spec['name'],'sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'area_mm2':g.area,'bounds_mm':g.bounds,'box_mm2':W*H,'source_transform_disjoint_count':len(set(tf.values())),'fixed_screen_alerts':issues,'inherited_tracks_per_net':ret,'new_routes':new,'positions':{r:[*p,a,bands[r]] for r,(p,a) in sorted(pos.items())}};(O/'layout.json').write_text(json.dumps(rep,indent=1)+'\n');print(g.area,'mm2; fixed alerts',issues,'retained',sum(ret.values()),'new',len(new));

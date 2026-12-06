"""Grid-search inspection seams on one physical six-layer board. Native DRC/refill/films are independent acceptance, not the search grid. Run after compose.py. Needs numpy/scipy/PIL and g++."""
import json,math,subprocess,ctypes,tempfile,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt as edt
from PIL import Image,ImageDraw
import pcbnew as k
D=Path(__file__).resolve().parent;bp=D.parents[1]/'hardware/mobile7-candidate/tidyboard.kicad_pcb';b=k.LoadBoard(str(bp));fps={f.GetReference():f for f in b.GetFootprints()};L=[k.F_Cu,k.In1_Cu,k.In2_Cu,k.In3_Cu,k.In4_Cu,k.B_Cu];m=k.FromMM
step=.125; xmin,ymin=96,99; W,H=998,805
xy=lambda p:(p.x/1e6,p.y/1e6)
idx=lambda a: (round((a[0]-xmin)/step),round((a[1]-ymin)/step))
pt=lambda a:k.VECTOR2I(round(a[0]*1e6),round(a[1]*1e6));xyg=lambda x,y:(xmin+x*step,ymin+y*step)
def poly(ps):return [tuple(idx(xy(a)) for a in ps.COutline(i).CPoints()) for i in range(ps.OutlineCount())]
# Each obstacle with owner and physical layer. Never place seams through a forbidden area or non-owner pad.
obs=[];hard=[[] for _ in L]; vh=[];holes=[]
for f in fps.values():
 for p in f.Pads():
  if p.GetDrillSize().x:holes.append((idx(xy(p.GetPosition())),max(p.GetDrillSize())/2e6))
  for l in L:
   if p.IsOnLayer(l):
    for poly0 in poly(p.GetEffectivePolygon(l,k.ERROR_OUTSIDE)):obs.append((p.GetNetname(),L.index(l),'polygon',(poly0,)))
for z in b.Zones():
 if z.GetIsRuleArea():
  for l in L:
   if z.GetLayerSet().Contains(l):
    if z.GetDoNotAllowTracks():hard[L.index(l)].extend(poly(z.Outline()))
    if z.GetDoNotAllowVias():vh.extend(poly(z.Outline()))
def trackobs(t):
 if isinstance(t,k.PCB_VIA):
  x,y=idx(xy(t.GetPosition()));holes.append(((x,y),t.GetDrillValue()/2e6));r=max(1,math.ceil(t.GetWidth(k.F_Cu)/1e6/step/2));
  for l in range(6):obs.append((t.GetNetname(),l,'ellipse',((x-r,y-r,x+r,y+r),)))
 else:
  vs=[t.GetStart(),t.GetEnd()];th=max(1,math.ceil(t.GetWidth()/1e6/step))
  if isinstance(t,k.PCB_ARC):vs.insert(1,t.GetMid())
  obs.append((t.GetNetname(),L.index(t.GetLayer()),'line',(tuple(idx(xy(v)) for v in vs),th)))
# Padless remnant of the former pre-shunt pack spine. Never leave a dangling antenna.
b.BuildConnectivity();removed=[]
for t in list(b.GetTracks()):
 if t.GetNetname()=='+PACK_PROTECTED' and xy(t.GetStart())==(154.426367,151.181367):
  island=list(b.GetConnectivity().GetConnectedItems(t));assert not any(isinstance(v,k.PAD) for v in island)
  for v in island:
   if isinstance(v,k.PCB_TRACK):removed.append(v);b.Remove(v)
  break
for t in list(b.GetTracks()):
 if t.GetNetname()=='GPIO22' and xy(t.GetStart())==(185.93,125.725):removed.append(t);b.Remove(t)
# Force-pad escape on motor cell. Through hole checked on all films, no Kelvin bridge.
v=k.PCB_VIA(b);v.SetPosition(pt((202.625,130.125)));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(k.F_Cu,k.B_Cu);v.SetWidth(m(.65));v.SetDrill(m(.30));v.SetNet(b.FindNet('MOTOR_CABLE'));b.Add(v)
for t in b.GetTracks():trackobs(t)
# Targets use explicit series joins to the real power pins/buses and protected return only.
rows=[('RUN_IN','Q301.2','TP940.1',1.55),('FIVE_IN','C501.1','TP942.1',1.2),('+PACK_PROTECTED','J301.1','TP941.1',1.55),('+5V',(147.415,143.775,5),'TP943.1',1.55),('MOTOR_CABLE','J800.2',(202.625,130.125,1),1.2),('SERVO_12V_SW',(172.96,129.28,5),'TP960.1',1.2),('SERVO_12V_SW',(171.625,139.625,3),(172.96,129.28,5),.35),('+PACK_PROTECTED',(160.643333,156.682333,3),'J301.1',.35),('+3V3','R915.1','TP955.1',.25),('+3V3','TP955.1','TP965.1',.25),('MOBILE_OK','TP956.1','R967.1',.2),('G9_AON5','U900.3','TP944.1',.25),('G9_EN12','R916.2','TP947.1',.2),('TO_R916','R916.1','TP963.1',.2),('GPIO22',(183.7565,138.199,5),'TP962.1',.2),('G9_SHED','Q903.1','TP969.1',.2),('G9_CORE_OFF','Q904.1','TP970.1',.2),('G9_CLEAR','R906.2','TP946.1',.2),('G9_CORE_ON','R922.1','TP950.1',.2),('MOT_BLOCK','Q945.1','TP954.1',.2),('GND','Q945.2','TP945.1',.25),('MFAULT_N','Q945.3','TP971.1',.2),('PARK_PROOF','J945.2','TP949.1',.2),('PARK_EXC','J945.1','R938.2',.2),('G9_AON5','R938.1','TP944.1',.2)]
work=Path(tempfile.mkdtemp());subprocess.run(['c++','-std=c++17','-O3','-shared','-fPIC',str(D/'path.cpp'),'-o',str(work/'path.so')],check=True);lib=ctypes.CDLL(str(work/'path.so'));P=ctypes.c_void_p
lib.path.argtypes=[ctypes.c_int,ctypes.c_int,P,P,P,ctypes.c_int,P,ctypes.c_int,P,ctypes.c_int];lib.path.restype=ctypes.c_int
maskpoly=[(97.1,100.3),(188.3,100.3),(188.3,124.8),(216.8,124.8),(219.7,127.7),(219.7,190.8),(216.8,193.7),(188.3,193.7),(188.3,198.3),(97.1,198.3)];area=Image.new('L',(W,H),0);ImageDraw.Draw(area).polygon([idx(p) for p in maskpoly],fill=255)
def draw(im,kind,args):
 d=ImageDraw.Draw(im)
 if kind=='line':
  d.line(args[0],fill=0,width=args[1]);r=math.ceil(args[1]/2)
  for x,y in args[0]:d.ellipse((x-r,y-r,x+r,y+r),fill=0)
 else:getattr(d,kind)(*args,fill=0)
def term(n,s):
 if type(s)==tuple:return s[:2],[s[2]]
 r,p=s.split('.');p=fps[r].FindPadByNumber(p);assert p.GetNetname()==n,(s,n,p.GetNetname());return xy(p.GetPosition()),[j for j,l in enumerate(L) if p.IsOnLayer(l)]
status=[]
for n,src,dst,width in rows:
 def route(width):
  imgs=[area.copy() for _ in L];
  for own,l,kind,args in obs:
   if own!=n:draw(imgs[l],kind,args)
  for l in range(6):
   for polys in hard[l]:draw(imgs[l],'polygon',(polys,))
  ds=[edt(np.array(im)>0)*step for im in imgs];ok=np.ascontiguousarray(np.array(ds)>(width/2+.2+.25),dtype=np.uint8);diam=.95 if width>=1 else .65;via=np.ascontiguousarray(np.min(ds,axis=0)>diam/2+.35,dtype=np.uint8);vim=Image.fromarray(via);d=ImageDraw.Draw(vim)
  for p in vh:d.polygon(p,fill=0)
  for (x,y),r in holes:
   h=math.ceil((r+.25+(.225 if width>=1 else .15)+.1)/step);d.ellipse((x-h,y-h,x+h,y+h),fill=0)
  via=np.ascontiguousarray(vim);ends=[term(n,s) for s in (src,dst)];seeds=[]
  for (x,y),layers in ends:
   X,Y=idx((x,y));cells=[l*W*H+Y*W+X for l in layers if ok[l,Y,X]]
   if not cells:
    print('blocked terminal',n,(x,y),layers,[round(ds[l][Y,X],2) for l in layers],flush=True);return None
   seeds.append(np.array(cells,dtype=np.int32))
  out=np.empty(16000,dtype=np.int32);s,g=seeds;z=lib.path(W,H,ok.ctypes.data,via.ctypes.data,s.ctypes.data,len(s),g.ctypes.data,len(g),out.ctypes.data,len(out))
  if z<=0:return None
  pts=[(i//(W*H),*xyg(i%W,i//W%H)) for i in map(int,reversed(out[:z]))];clean=[pts[0]];prev=None
  for a,c in zip(pts,pts[1:]):
   delta=tuple(y-x for x,y in zip(a,c));
   if delta!=prev and clean[-1]!=a:clean.append(a)
   prev=delta
  if clean[-1]!=pts[-1]:clean.append(pts[-1]);
  clean=[(clean[0][0],*ends[0][0])]+clean+[(clean[-1][0],*ends[-1][0])];v=[];length=[0.]*6
  for (l,x,y),(ll,xx,yy) in zip(clean,clean[1:]):
   if l==ll:
    if abs(x-xx)+abs(y-yy)<1e-6:continue
    t=k.PCB_TRACK(b);t.SetStart(pt((x,y)));t.SetEnd(pt((xx,yy)));t.SetLayer(L[l]);t.SetWidth(m(width));length[l]+=math.hypot(x-xx,y-yy)
   else:
    t=k.PCB_VIA(b);t.SetPosition(pt((x,y)));t.SetViaType(k.VIATYPE_THROUGH);t.SetLayerPair(k.F_Cu,k.B_Cu);t.SetWidth(m(diam));t.SetDrill(m(.45 if width>=1 else .30));v.append([x,y]);
   t.SetNet(b.FindNet(n));b.Add(t);trackobs(t)
  return {'width_mm':width,'layer_lengths_mm':list(map(lambda a:round(a,3),length)),'through_vias':v}
 result=route(width);print(n,src,dst,result,flush=True);status.append({'net':n,'from':src,'to':dst,'path':result})
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(bp),b);(D/'seams.json').write_text(json.dumps(status,indent=2)+'\n')
# KiCad 10 may stop its internal iteration at 8 passes. Canonicalize in the isolated candidate ONLY;
# compare independent disk reload/refill film bodies and extracted partitions, not just a DRC count.
subprocess.run(['kicad-cli','pcb','drc','--refill-zones','--save-board','--schematic-parity','--severity-all','-o',str(work/'refilled.rpt'),str(bp)],check=True)

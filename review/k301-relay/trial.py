"""Regenerate a NONPROMOTED, editable native trial in a new disk directory (never the active design).
Usage: source seeed env, use Python with pcbnew+Shapely; python trial.py WORKDIR [pose-record.json].
"""
import json, math, pathlib, re, shutil, sys, heapq, itertools, hashlib
from shapely import box, Polygon, Point, LineString, union_all, STRtree
from shapely.affinity import rotate, translate
import pcbnew as k
import traceback
sys.excepthook=lambda typ,exc,tb: (print('EXCEPTION',typ,exc,flush=True),traceback.print_tb(tb))
P=pathlib.Path(__file__).resolve().parent; ROOT=P.parents[1]; W=pathlib.Path(sys.argv[1]).resolve(); dest=W/'hardware/size25-six'; src=ROOT/'hardware/size25-six'
assert not dest.exists() and W not in (ROOT,src,ROOT/'hardware'); shutil.copytree(ROOT/'hardware',W/'hardware'); shutil.copytree(P/'RelayStudy.pretty',dest/'RelayStudy.pretty'); model=pathlib.Path(__import__('os').environ.get('TE_MODEL',P/'TE_1393280-6.step'));
if model.exists(): shutil.copyfile(model,dest/'mechanical'/model.name)
board=dest/'tidyboard.kicad_pcb'; sch=dest/'battery.kicad_sch'; txt=sch.read_text(); sym=txt[txt.index('(symbol "Battery:Relay"'):txt.index(' (symbol "Battery:XT60"')]; oldnums=['A1','A2','12','11','14']; nums=['1','2','3','4','5']; sym=sym.replace('Battery:Relay','RelayStudy:MicroK').replace('"Relay_','"MicroK_').replace('"Value" "Relay"','"Value" "MicroK"');
for a,n in zip(oldnums,nums):sym=sym.replace(f'(number "{a}"',f'(number "{n}"')
(dest/'RelayStudy.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor) '+sym.replace('"RelayStudy:MicroK"','"MicroK"')+')\n');sch.write_text(txt.replace('(lib_symbols ','(lib_symbols '+sym+' ',1).replace('(lib_id "Battery:Relay")','(lib_id "RelayStudy:MicroK")').replace('Relay_THT:Relay_SPDT_Omron_G2RL-1-E','RelayStudy:TE_1393280-6').replace('G2RL-1-E DC12','V23086-C1001-A403').replace('82 Ω / 0.5 W','68 Ω / 0.5 W'))
for lib,kind in [('fp','pretty'),('sym','kicad_sym')]:
 f=dest/(lib+'-lib-table'); f.write_text(f.read_text().rstrip()[:-1]+' (lib (name "RelayStudy")(type "KiCad")(uri "${KIPRJMOD}/RelayStudy.'+kind+'")(options "")(descr "nonpromoted K301 trial"))\n)\n')
b=k.LoadBoard(str(board)); old=b.FindFootprintByReference('K301'); f=k.FootprintLoad(str(dest/'RelayStudy.pretty'),'TE_1393280-6'); f.SetFPID(k.LIB_ID('RelayStudy','TE_1393280-6'));f.SetReference('K301');f.SetValue('V23086-C1001-A403');f.SetPath(old.GetPath());f.SetSheetname(old.GetSheetname());f.SetSheetfile(old.GetSheetfile());f.Reference().SetVisible(False)
name={}; ncode={};
for num,oldnum in zip(nums,oldnums):
 p=next(x for x in old.Pads() if x.GetNumber()==oldnum); pn=f.FindPadByNumber(num); name[num]=p.GetNetname();ncode[num]=p.GetNetCode(); pn.SetNet(p.GetNet());pn.SetPinType('passive');pn.SetPinFunction({'1':'COIL+','2':'COIL−','3':'NC: RUN','4':'COM','5':'NO: CHARGE'}[num])
b.Remove(old);b.Add(f);b.FindFootprintByReference('R301').SetValue('68 Ω / 0.5 W'); vec=lambda v: k.VECTOR2I(*[round(x*1e6) for x in v]); xy=lambda v: tuple(round(x/1e6,8) for x in v)
F,B,I2,I3=k.F_Cu,k.B_Cu,k.In2_Cu,k.In3_Cu; layers=list(b.GetEnabledLayers().CuStack()); removed=[]; retained_objects=list(b.GetTracks())
for t in retained_objects:
 n=t.GetNetname(); l=t.GetLayer(); a,z=xy(t.GetStart()),xy(t.GetEnd()); points=[a,z]; mins=min(a[1],z[1]);xs=max(a[0],z[0]);
 drop=(n==name['3'] and ((l==F and mins>170) or (l==I2 and mins>=167.918))) or (n==name['5'] and ((l==F and mins>=160) or (l==I3 and mins>=160))) or (n==name['4'] and ((l in [F,B] and max(a[1],z[1])<=168.82 and xs>=155.25) or (l==I3 and (162.75,166.55) in points))) or (n==name['1'] and (l==I2 or isinstance(t,k.PCB_VIA) and a==(151.68,169.4)))
 drop |= n==name['4'] and l in [F,B,I2] and (171.9,173.15) in points and (171.9,182.35) not in points
 drop |= n==name['4'] and l==I3 and (161.729167,168.7875) in points
 drop |= n==name['3'] and l==I2 and (159.2,167.918) in points
 drop |= n=='/battery/DSG' and (165.114286,167.542857) in points
 if drop: b.Remove(t);removed.append([n,l,a,z]);continue
 if n==name['4'] and isinstance(t,k.PCB_VIA) and a in [(169.9,171.15),(170.1,172.3),(170.8,170.9)]:t.SetPosition(vec({(169.9,171.15):(169.94,170.85),(170.1,172.3):(170.50,173.90),(170.8,170.9):(172.00,170.40)}[a]))
# Reconnect the two old GND branches formerly joined by K301.A2 PTH, without enlarging this into a relief copper pocket.
v=k.PCB_VIA(b);v.SetPosition(vec((155.25,186.55)));v.SetWidth(900000);v.SetDrill(450000);v.SetNetCode(ncode['2']);b.Add(v)
# Translate middle of the existing 4.5 mm RUN trunk west by .35 mm (same width); do not neck-down the adjacent +5V or protected return.
for a,z in zip([(159.2,158.245),(158.85,159.45),(158.85,165.75)],[(158.85,159.45),(158.85,165.75),(159.2,167.918)]):
 t=k.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(z));t.SetLayer(I2);t.SetWidth(4500000);t.SetNetCode(ncode['3']);b.Add(t)
def geom(ps):
 def ring(r):return [xy(r.CPoint(i)) for i in range(r.PointCount())]
 return union_all([Polygon(ring(ps.Outline(i)),[ring(ps.Hole(i,j)) for j in range(ps.HoleCount(i))]) for i in range(ps.OutlineCount())]);
print('obstacles',layers,flush=True);obs={l:[] for l in layers}; cour=[]; window=box(142,150,176,189)
for fp in b.GetFootprints():
 if fp.GetReference()=='K301':continue
 g=geom(fp.GetCourtyard(k.F_CrtYd));
 if g.intersects(window):cour.append(g)
 for pad in fp.Pads():
  if not window.buffer(5).covers(Point(xy(pad.GetPosition()))):continue
  for l in layers:
   if pad.IsOnLayer(l):obs[l].append((pad.GetNetname(),geom(pad.GetEffectivePolygon(l))))
print('track obstacles',flush=True)
for t in b.GetTracks():
 a,e=xy(t.GetStart()),xy(t.GetEnd()); w0=LineString([a,e]) if a!=e else Point(a)
 if not w0.intersects(window.buffer(4)):continue
 for l in layers:
  if t.IsOnLayer(l):
   w=t.GetWidth(l) if isinstance(t,k.PCB_VIA) else t.GetWidth();obs[l].append((t.GetNetname(),w0.buffer(w/2e6+.003)))
print('pad centres',flush=True);cour=union_all(cour); pc=box(-6.375,-6.875,6.375,6.875); basepad={p.GetNumber():geom(p.GetEffectivePolygon(F)) for p in f.Pads()}; basecenter={p.GetNumber():xy(p.GetPosition()) for p in f.Pads()};
# Actual start/end coordinates of saved traces after removing prior contact fan-outs. Keep separate outward and sense flows.
jobs=[('4',F,4.,(171.9,173.15)),('4',B,4.,(171.9,173.15)),('4',I2,4.,(171.9,173.15)),('3',I2,2.6,(159.2,167.918)),('5',I3,2.4,(157.6,160.36)),('1',F,.2,(151.68,169.4)),('4',F,.25,(154.163636,168.818182)),('4',I3,.25,(150.5,179.1))];
# All eight source vias retained; feed four nearby to COM where the trunk no longer covers them. Remaining four are still in the 4 mm feed.
jobs.extend([('4',F,1.1,(169,171.4)),('4',F,1.1,(169.94,170.85)),('4',F,1.1,(170.50,173.90)),('4',F,1.1,(172.00,170.40))]); pads_only=list(nums);name['d']='/battery/DSG';ncode['d']=b.FindNet(name['d']).GetNetCode();jobs.append(('d',I3,.2,(151.,179.8)))
# Other copper stays intact, never turn the reference or +5V foils into a substitute pack plane.
fixed={(i,l):union_all([g for n,g in obs[l] if n!=name[i]]) for i in list(nums)+['d'] for l in layers}; obstacles={i:union_all([fixed[i,l] for l in layers]) for i in nums}
def posegeom(x,y,ang):
 return ({i:translate(rotate(g,ang,origin=(0,0)),x,y) for i,g in basepad.items()},{i:xy(vec(translate(rotate(Point(*pt),ang,origin=(0,0)),x,y).coords[0])) for i,pt in basecenter.items()})
def seg(a,z):return LineString([a,z]) if a!=z else Point(*a)
def gridroute(a,z,ob):
 if not seg(a,z).intersects(ob):return [a,z]
 grid=.45; near=lambda p:(round(p[0]/grid),round(p[1]/grid)); pt=lambda q:(q[0]*grid,q[1]*grid);d=lambda p,q: math.dist(p,q);i0=near(a);op=[];known={};parents={};
 for dx in (-1,0,1):
  for dy in (-1,0,1):
   node=(i0[0]+dx,i0[1]+dy);p=pt(node)
   if not seg(a,p).intersects(ob):known[node]=d(a,p);heapq.heappush(op,(d(a,p)+d(p,z),node));parents[node]=None
 while op:
  _,v=heapq.heappop(op);p=pt(v)
  if d(p,z)<5 and not seg(p,z).intersects(ob):
   seq=[z,p];
   while parents[v] is not None:v=parents[v];seq.append(pt(v))
   seq=(seq+[a])[::-1];clean=[seq[0]];j=0
   while j<len(seq)-1:
    j=next(n for n in range(len(seq)-1,j,-1) if not seg(clean[-1],seq[n]).intersects(ob));clean.append(seq[j])
   return clean
  for dx,dy in ((-1,0),(0,-1),(0,1),(1,0),(-1,-1),(-1,1),(1,-1),(1,1)):
   w=(v[0]+dx,v[1]+dy);q=pt(w);g=known[v]+d(p,q)
   if 144<q[0]<175 and 151<q[1]<188 and g<known.get(w,1e9)-1e-6 and not seg(p,q).intersects(ob):known[w]=g;parents[w]=v;heapq.heappush(op,(g+d(q,z),w))
 return []
if len(sys.argv)>2:
 rec=json.loads(pathlib.Path(sys.argv[2]).read_text());x,y,ang=rec['pose'];routes=rec['routes']
else:
 # Search both former relay bay and west edge of the retired, underside F201 bay. Reject all foreign metal beneath PTHs.
 cand=[]; near_miss=[]; counts=[0,0,0]; import shapely; gridpts=[(x/2,y/2,ang) for ang in [0,90,180,270] for x in range(307,340) for y in range(329,365)];
 gridpts += [(167+dx*.05,167+dy*.05,180) for dx in range(-9,10) for dy in range(-10,11)]
 for ang in [0,90,180,270]:
  gpin,centr=posegeom(0,0,ang);cg=rotate(pc,ang,origin=(0,0)); half={i:gpin[i].bounds for i in nums};
  for x,y,aa in gridpts:
   if aa!=ang:continue
   counts[0]+=1; c=translate(cg,x,y);
   if c.intersects(cour):continue
   counts[1]+=1
   posed={i:translate(gpin[i],x,y) for i in nums}; bad=[(i,obstacles[i].intersection(g.buffer(.25)).area) for i,g in posed.items() if obstacles[i].distance(g)<.25];
   if bad:near_miss.append((len(bad),sum(v for i,v in bad),x,y,ang,bad));continue
   counts[2]+=1;cent={i:(p[0]+x,p[1]+y) for i,p in centr.items()};score=0
   cent['d']=(166.2,165.3)
   for i,l,w,a in jobs:
    g=seg(a,cent[i]);score+=g.length*(w+.20)+12*max(0,w/2+.25-g.distance(fixed[i,l]));
   cand.append((score,x,y,ang))
 print('searched/clear courtyard/clear all foreign PTH metal',counts,'near',sorted(near_miss)[:6],flush=True);best=None
 if not cand:
  for _,_,x,y,ang,bad in sorted(near_miss)[:8]:
   pads,_=posegeom(x,y,ang); print((x,y,ang),[(i,l,n) for i,_ in bad for l in layers for n,g in obs[l] if n!=name[i] and g.distance(pads[i])<.25],flush=True)
 for _,x,y,ang in sorted(cand)[:5]:
  pads,cent=posegeom(x,y,ang);cent['d']=(166.2,165.3);added={l:[] for l in layers};routes=[]
  for i,l,w,a in jobs:
   metal=union_all([fixed[i,l],*[g for n,g in pads.items() if n!=i],*[g for n,g in added[l] if n!=i]]); path=[]
   for ww in ([w,1.2,.9] if i=='5' else [w]):
    o=metal.buffer(ww/2+.22);shapely.prepare(o);path=gridroute(a,cent[i],o)
    if path:w=ww;break
   if not path:continue
   routes.append((i,l,w,path));added[l].append((i,LineString(path).buffer(w/2)))
  if best is None or len(routes)>len(best[3]):best=(x,y,ang,routes);print('improved',best[:3],len(routes),flush=True)
  if len(routes)==len(jobs):break
 if not best:raise SystemExit('No clear footprints');
 x,y,ang,routes=best
vias=[]
if len(sys.argv)>2:vias=rec.get('vias',[])
else:
 from layer_route import route
 pg,ce=posegeom(x,y,ang)
 for i,first,w,a,via,drill in [('5',I3,1.2,(157.6,160.36),1.30,.65),('1',F,.2,(151.68,169.4),.75,.35)]:
  if any(n==i for n,ll,ww,pa in routes):continue
  metal={l:union_all([fixed[i,l],*[g for n,g in pg.items() if n!=i],*[LineString(path).buffer(ww/2+.003) for n,ll,ww,path in routes if n!=i and ll==l],*[Point(p).buffer(d/2) for n,p,d,h in vias if n!=i]]) for l in layers}
  parts,vs,nodes=route([F,I2,I3,B],layers,metal,a,ce[i],first,w,via);print('multilayer',i,'expanded',nodes,'parts',parts,'vias',vs,flush=True)
  for ll,path in parts:routes.append((i,ll,w,path))
  for p in vs:vias.append((i,p,via,drill))
for i,pt,d,h in vias:
 v=k.PCB_VIA(b);v.SetPosition(vec(pt));v.SetWidth(round(d*1e6));v.SetDrill(round(h*1e6));v.SetNetCode(ncode[i]);b.Add(v)
f.SetOrientationDegrees(-ang);f.SetPosition(vec((x,y)))
for n,l,w,path in routes:
 for a,z in zip(path,path[1:]):
  if a==z:continue
  t=k.PCB_TRACK(b);t.SetStart(vec(a));t.SetEnd(vec(z));t.SetWidth(round(w*1e6));t.SetNetCode(ncode[n]);t.SetLayer(l);b.Add(t)
rec={'pose':[x,y,ang],'routes':routes,'vias':vias,'target_jobs':jobs,'removed':removed,'pads':{p.GetNumber():[p.GetNetname(),xy(p.GetPosition()),xy(p.GetDrillSize()),xy(p.GetSize())] for p in f.Pads()}}; (W/'routing.json').write_text(json.dumps(rec,indent=1)+'\n'); k.ZONE_FILLER(b).Fill(b.Zones()); k.SaveBoard(str(board),b); print('saved',board,flush=True)

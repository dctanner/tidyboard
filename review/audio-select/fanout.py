"""Reserve directed fine-pitch escapes before global search. Only same-process 0.5/0.25 vias, .20 traces."""
from geometry import *
import math,random,shapely as s

def plan(b,objects,refs,allow):
 F={f.GetReference():f for f in b.GetFootprints()};layers=[0,4,6,8,10,2];g=lambda q:s.Point(q);st={l:s.STRtree([z for z,n in objects[l]]) for l in layers+['drill']};new=[];planned={};tracks=[];vias=[]
 def legal(geo,l,net,sep):
  for i in st[l].query(geo,predicate='dwithin',distance=sep):
   n=objects[l][i][1]
   if n!=net and not n.startswith('FILL:'):return False
  return True
 def valid(gg,layer,net,sep):return legal(gg,layer,net,sep) and all(n==net or layer not in ll or gg.distance(z)>=sep for ll,z,n in new)
 jobs=[]
 for r,num in refs:
  f=F[r];sp=xy(f.GetPosition());p=next(z for z in f.Pads() if z.GetNumber()==str(num));net=p.GetNetname();org=xy(p.GetPosition());side=f.GetLayer();ox,oy=org
  if r=='CN1':axis=np.array([1.,0.]);sg=1
  else:
   box=p.GetBoundingBox();axis=np.array([1.,0.] if box.GetWidth()>box.GetHeight() else [0.,1.]);sg=np.sign(np.dot(np.array(org)-sp,axis)) or 1
  axis*=sg;tang=np.array([-axis[1],axis[0]]);options=[];db={}
  for sign in [1,-1]:
   for first in ([0,.25,.45,.8,1.12,1.4] if r in ('U1001','U1003','U1004','U1005') else [.45,.8,1.12,1.4]):
    mid=np.array(org)+axis*first*sign
    for dist in [0,.35,.65,1,1.4,1.8,2.2,2.8,3.5]:
     for off in ([0] if not dist else [0,.24,-.24,.50,-.50,.85,-.85,1.3,-1.3]):
      end=tuple(np.round(mid+axis*dist*sign+tang*off,5));v=g(end);line=s.LineString([org,mid,end]);key=(end,tuple(mid));
      if not valid(line,side,net,.29998):continue
      if end not in db:db[end]=all(valid(v,l,net,.452) for l in layers) and legal(v,'drill',net,.38)
      if not db[end]:continue
      cost=line.length+(.55 if sign==-1 else 0)+.2*abs(off);options.append((cost,org,tuple(mid),end,side,net))
  jobs.append((len(options),r,str(num),sorted(options,key=lambda x:x[0])));
 print('fan candidates',[(r,num,len(opts)) for _,r,num,opts in jobs],flush=True)
 rng=random.Random(17);dedup={};best=[];E={};Z={}
 for size,r,num,opts in jobs:
  cap={};name=r+'.'+num
  for cost,org,mid,end,side,net in opts:
   if end in cap:continue
   line=s.LineString([org,mid,end]);obj=(cost,org,mid,end,side,net);cap[end]=obj;E[obj]=line;Z[obj]=g(end)
  dedup[name]=list(cap.values())
 for loop in range(350):
  chosen={};order=sorted(dedup,key=lambda name:len(dedup[name])*(1 if loop==0 else rng.uniform(.45,1.65)))
  for name in order:
   for o in sorted(dedup[name],key=lambda z:z[0]+(rng.uniform(0,1.5) if loop else 0)):
    if all((z[5]==o[5] or ((z[4]!=o[4] or E[z].distance(E[o])>=.403) and E[z].distance(Z[o])>=.553 and E[o].distance(Z[z])>=.553)) and Z[z].distance(Z[o])>=.704 for z in chosen.values()):chosen[name]=o;break
  if len(chosen)>len(best):best=chosen.copy()
  if len(best)==sum(bool(q) for q in dedup.values()):break
 for name,(cost,org,mid,end,side,net) in best.items():
  tracks.append((side,net,[org,mid,end]));planned[name]=(end,6,net,name)
 print('FANOUT',len(planned),'of',len(refs),'missing',[(r,n) for _,r,n,_ in jobs if r+'.'+n not in planned],flush=True)
 for i,(side,net,pts) in enumerate(tracks):
  for j,(u,v) in enumerate(zip(pts,pts[1:])):
   if u==v:continue
   t=k.PCB_TRACK(b);t.SetLayer(side);t.SetStart(vec(u));t.SetEnd(vec(v));t.SetWidth(200000);t.SetNet(b.FindNet(net));t.SetUuid(k.KIID(uid('fanT%d:%d'%(i,j))));b.Add(t)
  vi=k.PCB_VIA(b);vi.SetPosition(vec(pts[-1]));vi.SetViaType(k.VIATYPE_THROUGH);vi.SetWidth(500000);vi.SetDrill(250000);vi.SetNet(b.FindNet(net));vi.SetUuid(k.KIID(uid('fanV%d'%i)));b.Add(vi)
 return planned

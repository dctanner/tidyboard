"""Local control/terminal ECO on an already connected native. Retains all switch
contacts, independent full-gauge plated interlock launches, Kelvin returns and
three distinct +3V3 probe branches with the original capped barrel.
"""
from local import *
def run(src,dst,config,report):
 b=k.LoadBoard(str(src));fs=b.FindFootprintByReference;tracks=list(b.GetTracks());key=lambda t:t.m_Uuid.AsString();cells={};oldxy={};moves={};anchors={}
 for r,v in config.items():
  if r in ('arm_legend','host_legend'):
   prefix='SW900 ARM' if r=='arm_legend' else 'J530 HOST HS';(text,)=[t for t in b.GetDrawings() if t.GetClass()=='PCB_TEXT' and t.GetText().startswith(prefix)]
   if r=='host_legend':text.SetText('J530\nHOST HS')
   text.SetPosition(V(v));continue
  f=fs(r);assert r in ('J301','TP907','SW900','H1','H2','H4','TP553','TP554');ps=[(p.GetNetname(),M(p.GetPosition()),p) for p in f.Pads()];pos=f.GetPosition();x,y,angle,*flip=v
  if flip and flip[0]:f.Flip(pos,k.FLIP_DIRECTION_TOP_BOTTOM)
  f.Rotate(pos,k.EDA_ANGLE(angle,k.DEGREES_T));f.SetPosition(V((x,y)));moves[r]=v
  for n,p,pd in ps:anchors[(n,p)]=M(pd.GetPosition())
  if r=='J301':
   assert angle==0;anchors[('GND',(181.28,196.5))]=(181.28+x-175.2,196.5+y-196.5)
 for r,ids in [('TP553',{'1931ce1c','f59a5ef0'}),('TP554',{'65abbcf0','862fe37a'})]:
  if r in config:
   n,q=next((n,q) for n,q in anchors if q==({'TP553':(134.1,75.),'TP554':(133.4,81.5)}[r]));p=anchors[n,q];bank=[t for t in tracks if key(t)[:8] in ids];assert len(bank)==2 and all(t.GetNetname()==n and t.GetClass()=='PCB_VIA' for t in bank)
   for t in bank:t.Move(V(p)-V(q))
 selector=set(anchors);jobs=[];removed=set()
 if 'SW900' in config:
  # Reach the real BIAS rail junction and ARM via rather than reconnecting to
  # obsolete elbows at the original actuator. Keep both pairs of PTH poles.
  for first,last,n,layer,p,q in [('46ce0063','551fe865','G9_AON5',k.In2_Cu,(151.0409,198.1797),(142.,199.)),('0fed8710','844c5c3b','G9_ARM',k.In3_Cu,(143.1121,197.0371),(142.,203.5))]:
   for t in tracks:
    if key(t)[:8] in (first,last):removed.add(key(t));drop(b,t)
   jobs.append(('arm:'+first,n,layer,.2,p,anchors[n,q]))
 if 'TP907' in config:
  z=next(t for t in tracks if key(t).startswith('49e945fc'));z.SetPosition(V(anchors[('+3V3',(126.,202.5))]));keys=('478651df','f7005aa4');rows=[t for t in tracks if key(t)[:8] in keys];assert len(rows)==2
  for t in rows:drop(b,t)
  jobs.append(('TP907.R915','+3V3',k.B_Cu,.2,(129.075,200.),M(z.GetPosition())))
 for t in tracks:
  if 'TP907' in config and t in rows:continue
  if key(t) in removed or t.GetClass()!='PCB_TRACK':continue
  uid0=key(t);n=t.GetNetname();a,c=M(t.GetStart()),M(t.GetEnd())
  if (n,a) not in selector and (n,c) not in selector:continue
  jobs.append((uid0,n,t.GetLayer(),t.GetWidth()/1e6,anchors.get((n,a),a),anchors.get((n,c),c)));drop(b,t)
 ix=Index(b);placed=[]
 for uid0,n,l,w,a,c in sorted(jobs,key=lambda t:-t[3]):
  if ix.clear(n,l,w,a,c):path=[a,c]
  else:
   if not all(ix.clear(n,l,w,p,p) for p in (a,c)):raise ValueError(('terminal',uid0,[(q,ix.clear(n,l,w,q,q)) for q in (a,c)]))
   for step,margin in [(1,18),(.5,10),(.25,5)]:
    try:path=ix.path(n,l,w,a,c,step,margin);break
    except ValueError:pass
   else:raise ValueError(('unroutable',uid0))
  for j,(p,q) in enumerate(zip(path,path[1:])):
   t=k.PCB_TRACK(b);t.SetUuid(uid('control:'+uid0+':'+str(j)));t.SetNetCode(b.FindNet(n).GetNetCode());t.SetLayer(l);t.SetWidth(round(w*1e6));t.SetStart(V(p));t.SetEnd(V(q));b.Add(t);ix.insert(t)
  placed.append(dict(previous=uid0,net=n,width=w,layer=k.LayerName(l),points=path))
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(dst),b);report.write_text(json.dumps(dict(source=hashlib.sha256(src.read_bytes()).hexdigest(),moves=moves,routes=placed),indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),json.loads(sys.argv[3]),Path(sys.argv[4]))

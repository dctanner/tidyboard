"""Incremental route completion from actual native ratsnest, not guessed legacy endpoints."""
import os,json,math,itertools
from geometry import *
def close(v):
 b=v['b'];A=v['A'];W=v['W'];L=v['L'];cn=b.GetConnectivity();ids=lambda t:t.m_Uuid.AsString();tracks=list(b.GetTracks());ix={ids(t):t for t in tracks};ix.update({ids(p):p for f in b.GetFootprints() for p in f.Pads()});D=json.load(open(os.environ['REPAIR']));dang={i['uuid'] for item in D['violations'] if item['type'] in ('via_dangling','track_dangling') for i in item['items']};stats=[]
 def opts(ob):
  ni=ob.GetNetname();arr={};got={ids(z) for z in cn.GetConnectedItems(ob)}|{ids(ob)};hasdang=got&dang
  for ident in got:
   if ident not in ix:continue
   t=ix[ident];flag=(0 if ident in hasdang else 6 if hasdang else 2);states=[]
   if isinstance(t,k.PCB_VIA):
    occupied={p.GetLayer() for p in cn.GetConnectedTracks(t) if p.GetStart()==t.GetPosition() or p.GetEnd()==t.GetPosition()};states=[(xy(t.GetPosition()),l) for l in L if l not in occupied or not hasdang]
   elif isinstance(t,k.PAD):states=[(xy(t.GetPosition()),l) for l in L if t.IsOnLayer(l)]
   elif isinstance(t,k.PCB_TRACK):states=[(xy(p),t.GetLayer()) for p in [t.GetStart(),t.GetEnd()] if t.GetLayer() in L]
   for pos,l in states:
    pp=(pos,l,ni,ident);arr[pp]=min(flag,arr.get(pp,8))
  return arr
 if os.getenv('GROUND'):
  vs=[t for t in tracks if isinstance(t,k.PCB_VIA) and t.GetNetname()=='GND'];
  for r,num in [tuple(t.split('.')) for t in os.getenv('GROUND').split(',')]:
   z=b.FindFootprintByReference(r).FindPadByNumber(num);src=xy(z.GetPosition());ok=False
   for t in sorted(vs,key=lambda ob:math.dist(src,xy(ob.GetPosition())))[:25]:
    for l in v['L']:
     old=len(v['log']);v['connect']((src,2,'GND',r+'.'+num),(xy(t.GetPosition()),l,'GND',ids(t)),.15)
     if len(v['log'])>old:ok=True;break
    if ok:break
   stats.append(['GND',r,num,ok]);print('GROUND_RESULT',stats[-1],flush=True)
 for item in D['unconnected_items']:
  ia,ib=[i['uuid'] for i in item['items']];
  if ia not in ix or ib not in ix:continue
  a,d=ix[ia],ix[ib];n=a.GetNetname();assert n==d.GetNetname()
  if n=='GND':continue
  if ib in {ids(z) for z in cn.GetConnectedItems(a)}:continue
  x,y=opts(a),opts(d);pairs=sorted((f+g,math.dist(p[0],q[0])+(p[1]!=q[1])*1.25,p,q) for p,f in x.items() for q,g in y.items());ok=False;seen=set()
  for _,_,p,q in pairs:
   t=p[:2],q[:2]
   if t in seen:continue
   seen.add(t);old=len(v['log']);v['connect'](p,q,.15 if v['fine'] else .20)
   if len(v['log'])>old:ok=True;break
   if len(seen)>=int(os.getenv('ATTEMPTS','160')):break
  stats.append([n,len(seen),ok]);print('REPAIR_RESULT',stats[-1],flush=True)
 k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(A/'tidyboard.kicad_pcb'),b);json.dump(dict(summary=stats,routed=v['log']),open(W/('repair-'+os.getenv('OFFSET','0')+'.json'),'w'),indent=1)

"""Restore mating-plane access and mounting drill clearance locally. Uses same-revision registered copper and source guages; never route through a CM5 hole or game the envelope. Not a finished placement."""
import sys,json,math,hashlib,itertools,collections,uuid
from pathlib import Path
from build import k,V,N,xy,Index,inside
from shapely import Point,box,MultiPoint,union_all,STRtree
from fabstack import files
from plot_check import read_x2,geom,classify

def main(B,regfile,report):
 b=k.LoadBoard(str(B));j=json.loads(regfile.read_text());assert j['board_sha256']==hashlib.sha256(B.read_bytes()).hexdigest();cam=regfile.parent/'films';assert len(files(cam,8))==8;ls=tuple(b.GetEnabledLayers().CuStack());fs={f.GetReference():f for f in b.GetFootprints()};tracks={N(t):t for t in b.GetTracks()};ret=tracks['abefe677-e8a4-5366-a99b-cb3b0690d481'];assert isinstance(ret,k.PCB_VIA) and ret.GetNetname()=='GND';old=xy(ret.GetPosition());new=(old[0]-.23,old[1]-.50);ix=Index(ls)
 for t in [*b.GetTracks(),*b.GetPads()]:ix.insert(t,None)
 film_rx=union_all([geom(o) for o,a in read_x2(next(cam.glob('*.gbl'))) if (a.get('.N')or('',))[0]=='PCIE_RX_N']);drills=[t.GetEffectiveHoleShape() for t in b.GetPads() if t.GetDrillSize().x]+[k.SHAPE_CIRCLE(t.GetPosition(),t.GetDrillValue()//2) for t in b.GetTracks() if isinstance(t,k.PCB_VIA) and N(t)!=N(ret)]
 for i,j in sorted(itertools.product(range(-20,21),repeat=2),key=lambda z:math.hypot(*z)):
  new=tuple(round(old[h]+.14*t,6) for h,t in enumerate((i,j)));ret.SetPosition(V(new));
  if not ix.collision(ret,None,.20) and film_rx.distance(Point(new[0],-new[1]))>=.54 and all(not k.SHAPE.Collide(k.SHAPE_CIRCLE(V(new),ret.GetDrillValue()//2),d,451000) for d in drills):break
 else:raise ValueError('no clear local return barrel; original PCIe short unresolved')
 before={n:xy(f.GetPosition()) for n,f in fs.items()};moves={}
 def mv(r,dx,dy):fs[r].Move(V((dx,dy)));moves[r]=[dx,dy]
 # Existing P0/H1 pads retain the short terminal connection; only .10 mm outwards at the 0.60 mm free-stroke plane. Wide power pads must pass native AND film recheck.
 for r,dx,dy in [('J611',0,-.10),('J530',0,-.10),('J201',0,.10),('HDMI1',-.10,0)]:mv(r,dx,dy)
 # A long whole-cell slide of J610 is not admissible if it collides with an unrelated fitted body. Check real connectors, posts, module drill and plated tails on both faces.
 def rects():
  out=[]
  for n,f in fs.items():
   f.BuildCourtyardCaches();cy=f.GetCourtyard(f.GetLayer());bb=cy.BBox() if cy.OutlineCount() else f.GetBoundingBox(False,False);q=box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6);
   if n not in ['H1','H2','H3','H4','MODULE1']:out.append((n,f.GetLayer(),q))
   for p in f.Pads():
    if p.GetDrillSize().x and n not in ['H1','H2','H3','H4']:
     bb=p.GetBoundingBox();out.append((n,-1,box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6).buffer(.23)))
  return out
 from shapely.affinity import translate
 rr=rects();group=['J610','R6','R7'];opts=[]
 for i in range(-95,96):
  dy=i*.25;score=0
  for n,l,q in rr:
   if n not in group:continue
   m=translate(q,-.10,dy)
   if m.bounds[1]<100.25 or m.bounds[3]>187.75:score+=1e4
   for nn,ll,p in rr:
    if nn not in group and (ll==l or -1 in (l,ll)):score+=m.intersection(p).area
  if abs(before['J610'][1]+dy-before['HDMI1'][1])<20:score+=100
  opts.append((score,abs(dy),dy))
 # Do not turn the current port drill conflict into other pad/body collisions.
 score,_,dy=min(opts);slide=dy if score<.001 else 0
 for n in group:mv(n,-.10,slide)
 if slide:
  # Transport only local port traces on this previously registered fragment, all other severed service nets remain a hold.
  for t in b.GetTracks():
   if t.GetNetname() in ('Net-(J610-CC1)','Net-(J610-CC2)'):t.Move(V((-.10,slide)))
 # Move only the two probed lands hit by the immutable module mounting hole shadow. No pad deletions. Retain a ledger of remaining open copper.
 mholes=[Point(xy(p.GetPosition())).buffer(p.GetDrillSize().x/2e6+.23) for p in fs['MODULE1'].Pads() if p.GetDrillSize().x];
 for r in ['TP553','C904']:
  f=fs[r];original=f.GetPosition();candidates=[]
  for i,h in sorted(itertools.product(range(-19,20),repeat=2),key=lambda p:math.hypot(*p)):
   tr=V((i*.25,h*.25));f.SetPosition(original+tr);ok=True
   for p in f.Pads():
    if not (p.IsOnLayer(k.F_Cu) or p.IsOnLayer(k.B_Cu)):continue
    bb=p.GetBoundingBox();reg=box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6)
    if any(reg.intersects(z) for z in mholes) or not all(inside(x,y,.30) for x in (reg.bounds[0],reg.bounds[2]) for y in (reg.bounds[1],reg.bounds[3])):ok=False;break
    if any(nn!=r and (ll==f.GetLayer() or ll==-1) and reg.distance(g)<.15 for nn,ll,g in rr):ok=False;break
   if ok:candidates=[i*.25,h*.25];break
  if candidates:moves[r]=candidates
  else:f.SetPosition(original)
 # No small post benefit can justify punching through a trace. Search using fresh registered track/via/pad artwork; zones may refill but avoid all non-GND power zones.
 ob=[]
 for ext in files(cam,8):
  for o,a in read_x2(next(cam.glob('*.'+ext))):
   n=(a.get('.N') or ('',))[0];
   if type(o).__name__=='Region' and classify(o)=='pour' and n=='GND':continue
   if a.get('.P') and a['.P'][0] in ('H1','H2','H3','H4'):continue
   ob.append(geom(o))
 ot=STRtree(ob);rr=rects();module=fs['MODULE1'];bb=module.GetBoundingBox(False,False);mods=box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6);bodies=[g for _,_,g in rr]+[mods];rt=STRtree(bodies);options=[]
 for i,z in itertools.product(range(8,153),range(8,169)):
  x,y=100+i/2,100+z/2;p=Point(x,y)
  if not inside(x,y,3.51) or rt.query(p,predicate='dwithin',distance=3.53).size or ot.query(p,predicate='dwithin',distance=1.94).size:continue
  options.append((x,y))
 loc={r:xy(fs[r].GetPosition()) for r in ('H1','H2','H3','H4')};initial=dict(loc)
 def merit(v):return MultiPoint(list(v.values())).convex_hull.area
 for _ in range(4):
  if not options:break
  best=max([(merit(dict(loc,**{r:q})),r,q) for r in loc for q in options if min(math.dist(q,m) for s,m in loc.items() if s!=r)>7.1],default=(-1,None,None))
  if best[0]<=merit(loc)+.01:break
  _,r,q=best;loc[r]=q;fs[r].SetPosition(V(q))
 b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(B),b);report.write_text(json.dumps(dict(board_sha256=hashlib.sha256(B.read_bytes()).hexdigest(),ret_via_before_after=[old,new],moves=moves,service_slide_best_proxy_area_score=score,post_candidates=len(options),mounts_before_after=[initial,loc],mount_hull_before_after=[merit(initial),merit(loc)]),indent=1)+'\n')
if __name__=='__main__':main(*map(Path,sys.argv[1:4]))

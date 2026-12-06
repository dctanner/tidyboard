"""Repair existing TMDS trunks at movable native two-segment joints. Prefer restoring
coupled .261-mm pitch over added meanders; no vias, width/stack/group or endpoint changes.
Read signed pad-path deltas from actual copper. Exact DRC/refill, CAM and SI remeasurement
are mandatory afterwards. This is not an impedance or eye-test certificate.
"""
import sys,math,hashlib,json,collections
from pathlib import Path
import numpy as np,pcbnew as k,shapely as s
from shapely import Point,LineString,Polygon,box,STRtree,union_all
from shapely.ops import nearest_points
B,J,O=map(Path,sys.argv[1:4]);b=k.LoadBoard(str(B));rows=json.load(open(J));src=hashlib.sha256(B.read_bytes()).hexdigest();tr=list(b.GetTracks());uid=lambda o:o.m_Uuid.AsString();xy=lambda p:tuple(v/1e6 for v in p);V=lambda p:k.VECTOR2I(*[round(v*1e6) for v in p]);mm=lambda p:tuple(round(float(x),6)for x in p)
def geom(o,l):
 ps=k.SHAPE_POLY_SET();o.TransformShapeToPolygon(ps,l,0,2000,k.ERROR_OUTSIDE);pol=[]
 for i in range(ps.OutlineCount()):
  rr=[xy(q) for q in ps.COutline(i).CPoints()];
  if len(rr)>=3:pol.append(Polygon(rr).buffer(0))
 return union_all(pol)
obs={};wires={};fixed={};records=[];work=box(95,140,116,198)
for l in (k.F_Cu,k.B_Cu):
 obs[l]=[]
 for o in [*tr,*b.GetPads()]:
  if not o.IsOnLayer(l):continue
  box0=o.GetBoundingBox(); bb=box(*[v/1e6 for v in (box0.GetLeft(),box0.GetTop(),box0.GetRight(),box0.GetBottom())]);
  if not bb.intersects(work):continue
  obs[l].append((o.GetNetname(),uid(o),geom(o,l)))
series=[q for q in rows if q['channel'].startswith('HDMI')];usb=[q['length_proxy_skew_mm'] for q in rows if q['channel']=='USB2'];assert len(usb)==2
# Common service trunk: minimise worst flip skew rather than optimising one pad
# and worsening the other. Re-run physical pad shortest paths for both orientations.
series.append(dict(channel='USB2',length_proxy_skew_mm=sum(usb)/2))
for row in series:
 stem=row['channel'];skew=row['length_proxy_skew_mm'];initial=skew;wid=.138 if stem=='USB2' else .109;mgap=.294 if stem=='USB2' else .263
 for iteration in range(42):
  if abs(skew)<.018:break
  choices=[]
  for suffix in ('P','N'):
   name=stem+'_'+suffix;mate=stem+'_'+('N' if suffix=='P' else 'P');sign=1 if suffix=='P' else -1;required=-skew*sign
   for l in (k.F_Cu,k.B_Cu):
    local=[t for t in tr if t.GetNetname()==name and t.IsOnLayer(l)];segs=[t for t in local if t.GetClass()=='PCB_TRACK' and t.GetWidth()==round(wid*1e6)]; degree=collections.defaultdict(list)
    for t in local:
     degree[tuple(t.GetStart())].append(t);degree[tuple(t.GetEnd())].append(t)
    # Use current native lines for mates already adjusted, not stale first-iteration traces.
    matepaths=[LineString([xy(t.GetStart()),xy(t.GetEnd())]) for t in tr if t.GetNetname()==mate and t.GetClass()=='PCB_TRACK' and t.GetLayer()==l];
    if not matepaths:continue
    mg=union_all(matepaths)
    other=STRtree([g for n,i,g in obs[l] if n not in (name,mate)]);mgeo=STRtree([geom(t,l) for t in tr if t.GetNetname()==mate and t.IsOnLayer(l)]);segid=set(map(uid,segs));
    def mscore(line):
     samples=s.line_interpolate_point(line,[.15,.5,.85],normalized=True);dist=s.distance(samples,mg);return line.length*float(np.mean(np.minimum(abs(dist-mgap),1.6)))
    for pt,inc in degree.items():
     if len(inc)!=2 or not all(uid(t)in segid for t in inc):continue
     A,C=inc;p=np.array([v/1e6 for v in pt]);a=np.array(xy(A.GetEnd())if tuple(A.GetStart())==pt else xy(A.GetStart()));c=np.array(xy(C.GetEnd())if tuple(C.GetStart())==pt else xy(C.GetStart()));
     if p[1]<145 or p[1]>191.25 or c[1]<141 or a[1]<141 or np.linalg.norm(c-a)<.1:continue
     q0,q1,q2=Point(p),Point(a),Point(c);leg1=LineString([a,p]);leg2=LineString([p,c]);orig=leg1.length+leg2.length;base=mscore(leg1)+mscore(leg2);chord=LineString([a,c]);t0=np.array(chord.interpolate(chord.project(q0)).coords[0]);m=np.array(nearest_points(q0,mg)[1].coords[0]);dp=p-m;ld=np.linalg.norm(dp);tar=m+dp*(mgap/max(ld,1e-12));normal=np.array([-(c-a)[1],(c-a)[0]])/np.linalg.norm(c-a)
     # Interpolate to an analytically chosen exact cable-length correction if
     # the chosen target brackets it, retaining a real (nonzero) angle/segment.
     def le(z):return float(np.linalg.norm(z-a)+np.linalg.norm(z-c))
     trials=[]
     for aim in [tar,t0,p+normal*.25,p-normal*.25,p+normal*.5,p-normal*.5,p+normal*.95,p-normal*.95]:
      dx=aim-p;tot=le(aim)-orig
      if required*tot<=1e-8:continue
      if abs(tot)>abs(required):
       lo,hi=0.,1.
       for _ in range(20):
        h=(lo+hi)/2
        if (le(p+h*dx)-orig)*required<required*required:lo=h
        else:hi=h
       trials.append(p+hi*dx)
      trials.extend(p+f*dx for f in (.33,.67,1.))
     for z in trials:
      nz=mm(z);delta=le(z)-orig
      if abs(delta)<.004 or abs(skew+sign*delta)>=abs(skew)-.001 or min(np.linalg.norm(z-a),np.linalg.norm(z-c))<.06:continue
      if np.dot(z-a,c-z)<0:continue # forbid reverse/acute folded legs
      if nz[0]<97.51:continue # board edge plus 0.055 trace and 0.55 clearance
      ln1,ln2=LineString([a,nz]),LineString([nz,c]);ln=LineString([a,nz,c]);
      # Never move closer than existing scoped spacing; count .16 edge gap to
      # mate where room allows, .150 scoped TMDS group absolute floor.
      if other.query(ln,predicate='dwithin',distance=wid/2+.204).size:continue
      if mgeo.query(ln,predicate='dwithin',distance=wid/2+.1506).size:continue
      sc=mscore(ln1)+mscore(ln2)-base
      # Prefer reducing pitch error and length skew, strongly disfavor uncoupling.
      score=(abs(skew)-abs(skew+sign*delta))*.60 - sc -.025*np.linalg.norm(p-z)
      choices.append((score,abs(skew)-abs(skew+sign*delta),name,l,A,C,pt,nz,delta,sc));
  if not choices:break
  opts=[o for o in choices if o[0]>0]; best=max(opts or choices,key=lambda o:(o[0],o[1]));score,_,name,l,A,C,pt,nz,delta,sc=best
  for t in [A,C]:
   if tuple(t.GetStart())==pt:t.SetStart(V(nz))
   else:assert tuple(t.GetEnd())==pt;t.SetEnd(V(nz))
  skew+=(1 if name.endswith('_P') else -1)*delta;records.append(dict(net=name,layer=l,original_xy=[v/1e6 for v in pt],updated_xy=nz,added_path_mm=delta,pitch_integral_delta=sc,uuids=[uid(A),uid(C)]))
 print(stem,'initial/final geometric skew',initial,skew,flush=True)
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(O),b);O.with_name('retiming.json').write_text(json.dumps(dict(source=src,output=hashlib.sha256(O.read_bytes()).hexdigest(),joints=records),indent=2)+'\n')

#!/usr/bin/env python3
"""Outline-only trial in board coordinates, not an autorouter. Inputs must have one
closed orthogonal straight-line board-level perimeter (no internal profile cuts).
Fail closed; never write input or edit rules. Run DRC, CAM and fit on the result.
"""
from pathlib import Path
import argparse,json,math,uuid,hashlib,re,tempfile,shutil
import numpy as np
import pcbnew as k
from shapely import Polygon,Point,box,union_all
from shapely.geometry.polygon import orient
from shapely.affinity import rotate

mm=lambda v:tuple(x/1e6 for x in v)
def rectangle(bb):return box(*(x/1e6 for x in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())))
def poly(chain):return Polygon([mm(chain.CPoint(i)) for i in range(chain.PointCount())])
def boardpoly(b):
 p=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(p,False) and p.OutlineCount()==1 and not p.HoleCount(0),'requires a single explicit perimeter';return orient(poly(p.Outline(0)),1.)
def constraints(b,origin):
 groups={};copper=list(b.GetEnabledLayers().CuStack());assert len(copper)==6
 def keep(kind,g,margin):groups.setdefault(kind,[]).append(g.buffer(margin,join_style='mitre') if margin else g)
 # Conservative enclosing box incl full curved trace (not just endpoints), through vias and pad/drill. Preserve nearby reference and room for fabrication scatter.
 lim=b.GetDesignSettings().m_CopperEdgeClearance/1e6;assert lim>=.5
 for t in b.GetTracks():
  n=t.GetNetname().upper();hs=any(s in n for s in ('DP','DM','USB','PCIE','HDMI','TX','RX','CLK','CTX','CRX','TMDS'))
  keep('conductor / via',rectangle(t.GetBoundingBox()),3.0 if hs else lim+.25)
 for f in b.GetFootprints():
  r=f.GetReference();keep('mounted envelope',rectangle(f.GetBoundingBox(False,False)),.30)
  for p in f.Pads():
   keep('pad / hole',rectangle(p.GetBoundingBox()),lim+.25)
   if r.startswith('H') and r[1:].isdigit() or r=='MODULE1':keep('mount / driver',Point(mm(p.GetPosition())),4.00 if r!='MODULE1' else 3.50)
  for t in [*f.GraphicalItems(),*f.GetFields()]:
   if t.GetLayer() in (k.F_SilkS,k.B_SilkS) and (not hasattr(t,'IsVisible') or t.IsVisible()):keep('printed legend',rectangle(t.GetBoundingBox()),.35)
  # Reserve local spreader/current-loop areas even on empty face. A guardband is not thermal qualification.
  if r in ('U500','U510','Q900','Q201','Q202','U201','U401','U301','K301','L510','D510'):keep('thermal room',rectangle(f.GetBoundingBox(False,False)),8.)
 for z in b.Zones():
  # Hold full non-ground pour outlines (including empty portions clipped by inherited edges) and keepouts. Broad GND sheets alone can retreat.
  if z.GetIsRuleArea() or z.GetNetname()!='GND':
   for i in range(z.Outline().OutlineCount()):keep('keepout / power',poly(z.Outline().Outline(i)),.55)
 for t in b.GetDrawings():
  if t.GetLayer() in (k.F_SilkS,k.B_SilkS):keep('printed legend',rectangle(t.GetBoundingBox()),.35)
  elif t.GetLayer() in copper:keep('copper graphic',rectangle(t.GetBoundingBox()),lim+.25)
 # Clipping ONLY to initial edge preserves exact existing on-board support of already overhanging sockets; cannot authorize new overhang.
 pieces={n:union_all(gs).intersection(origin) for n,gs in groups.items()};return union_all(list(pieces.values())),{n:len(gs) for n,gs in groups.items()}

def round_edges(vertices,radius,protected=None):
 """Return native tangent arcs and lines plus dense proxy solely for trial collision checks."""
 vs=np.asarray(vertices);a=[]
 for i,p in enumerate(vs):
  u,v=vs[i-1]-p,vs[(i+1)%len(vs)]-p;u,v=u/np.linalg.norm(u),v/np.linalg.norm(v);th=math.acos(np.clip(np.dot(u,v),-1.,1.));assert math.radians(89.99)<=th<math.pi-1e-8
  d=radius/math.tan(th/2);c=p+(u+v)/np.linalg.norm(u+v)*radius/math.sin(th/2);s,e=p+u*d,p+v*d;mid=c+(p-c)/np.linalg.norm(p-c)*radius
  # A sharp *outside* 90°/135° corner does not need a tiny router. Keep it where a fillet would encroach on a supported edge. All inside corners retain the specified radius.
  convex=u[0]*v[1]-u[1]*v[0]<0
  if protected is not None and convex and Polygon([p,s,e]).intersection(protected).area>1e-8:s=mid=e=c=p;d=0
  a.append((s,mid,e,c,d))
 shapes=[];outline=[]
 for i,(s,m,e,c,d) in enumerate(a):
  q=a[(i+1)%len(a)][0];assert np.linalg.norm(vs[i]-vs[(i+1)%len(vs)])>d+a[(i+1)%len(a)][4]+.25
  if not d:
   outline.append(s);shapes.append(('line',e,q));continue
  start=math.atan2(*(s-c)[::-1]);end=math.atan2(*(e-c)[::-1]);delta=(end-start+math.pi)%(2*math.pi)-math.pi
  for j in range(33):
   t=start+delta*j/32;outline.append(c+radius*np.array([math.cos(t),math.sin(t)]))
  shapes.extend([('arc',s,m,e),('line',e,q)])
 return shapes,Polygon(outline)

def normloop(v):
 # KiCad can start the loop on any edge. Remove exact coincident/collinear edges. Stable origin follows native geometry, not file enumeration.
 p=orient(Polygon(v).simplify(.000002,preserve_topology=False),1.);return list(p.exterior.coords)[:-1]
def search(initial,needed,angular=True,r=1.):
 v=normloop(initial.exterior.coords);assert all(abs(p[0]-q[0])<1e-7 or abs(p[1]-q[1])<1e-7 for p,q in zip(v,v[1:]+v[:1])), 'input must be orthogonal in current working axes'
 # Clean sub-tool jogs by trying both adjacent projections. No hardcoded source-coordinate exceptions.
 for _ in range(8):
  short=next((i for i in range(len(v)) if math.dist(v[i],v[(i+1)%len(v)])<2*r+.25),None)
  if short is None:break
  i=short;vv=v[i:]+v[:i];a,b,c,d=map(np.array,[vv[-1],vv[0],vv[1],vv[2]]);opts=[]
  for trial in ([tuple(a+c-b),*vv[1:-1]],[*vv[:1],tuple(d+b-c),*vv[3:]]):
   P=Polygon(trial)
   if P.is_valid and needed.difference(P).area<1e-7:opts.append(P)
  assert opts,'sub-tool step cannot be simplified without moving protected geometry';v=normloop(min(opts,key=lambda x:x.area).exterior.coords)
 base=Polygon(v);added=base.difference(initial);assert added.area<25,'short-step repair adds too much material'
 needed=needed.buffer(.125,join_style='mitre').intersection(initial).intersection(base)
 def safe(P):return P.is_valid and not P.interiors and needed.difference(P).area<1e-8
 # Search single-edge inward offsets at 0.25mm pitch. A notch is never punched into the middle of a long edge.
 # Check only removed local quadrilateral against the already unioned obligations.
 for _ in range(2):
  for i in range(len(v)):
   a=np.array(v[i]);j=(i+1)%len(v);b=np.array(v[j]);u=(b-a)/np.linalg.norm(b-a);n=np.array([-u[1],u[0]]);best=None
   for step in range(1,161):
    s=step*.25*n;vv=v.copy();vv[i],vv[j]=tuple(a+s),tuple(b+s);P=Polygon(vv)
    if not P.is_valid or P.area>=Polygon(v).area or not Polygon(v).buffer(1e-8).covers(P) or math.dist(vv[i-1],vv[i])<2*r+.55 or math.dist(vv[j],vv[(j+1)%len(v)])<2*r+.55 or not safe(P):break
    best=vv
   if best:v=best
 # Corner combinations restricted to 45° cuts. Leave load-bearing straight edges (at least 4mm). Rounded tips near blockers validated below.
 if angular:
  out=[];last=0;first=0
  for i,p in enumerate(map(np.array,v)):
   a=np.array(v[i-1])-p;b=np.array(v[(i+1)%len(v)])-p;A,B=np.linalg.norm(a),np.linalg.norm(b);L=0
   if a[0]*b[1]-a[1]*b[0]<0:
    for s in np.arange(1.5,min(A-last-4,B-(first if i==len(v)-1 else 0)-4,40),.25):
     cut=Polygon([p,p+a*s/A,p+b*s/B]);
     if cut.intersection(needed).area>1e-8:break
     L=s
   out+=([tuple(p+a*L/A),tuple(p+b*L/B)] if L else [tuple(p)]);last=L
   if i==0:first=L
  v=out
 # Fillet ALL corners; if tangent arcs would remove required rim, back out straight cuts by retry via alternate mode or explicitly fail rather than clipping a launch.
 shapes,P=round_edges(v,r,needed);delta=needed.difference(P).area
 if delta>1e-7:raise ValueError(f'fillet removes {delta:.6f} mm² protected area; reject')
 return shapes,P

def in_outline_frame(base,needed,angled):
 # Align an oblique orthogonal profile into its own frame. Keep a world-frame
 # bbox for conservative curved/body masks. Numeric guards never excuse a move
 # of the original footprints. A true non-orthogonal/non-line source is rejected.
 a,b=max(zip(base.exterior.coords,list(base.exterior.coords)[1:]),key=lambda ab:math.dist(*ab));angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]));angle=(angle+45)%90-45
 if abs(angle)<1e-7:return search(base,needed,angled)
 x,y=base.centroid.coords[0];P=rotate(base,-angle,origin=(x,y));N=rotate(needed,-angle,origin=(x,y));shapes,polygon=search(P,N,angled);c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
 def back(q):return (x+c*(q[0]-x)-s*(q[1]-y),y+s*(q[0]-x)+c*(q[1]-y))
 return [(m,*map(back,pts)) for m,*pts in shapes],rotate(polygon,angle,origin=(x,y))

def emit(text,shapes,count):
 # Match only KiCad 10 serializer's board-level gr_line blocks. Assert against
 # native count so malformed/custom inputs can never leave duplicate cuts.
 n=0
 def strip(m):
  nonlocal n
  if '(layer "Edge.Cuts")' not in m[0]:return m[0]
  n+=1;return ''
 text=re.sub(r'(?ms)^\t\(gr_line\n.*?^\t\)\n',strip,text);assert n==count
 rows=[]
 for i,(mode,*pts) in enumerate(shapes):
  fields=' '.join(f'({name} {p[0]:.6f} {p[1]:.6f})' for name,p in zip(('start','mid','end') if mode=='arc' else ('start','end'),pts));uid=uuid.uuid5(uuid.NAMESPACE_URL,f'tidyboard/trim/{i}/{fields}');rows.append(f'\t(gr_{mode} {fields} (stroke (width 0.05) (type default)) (layer "Edge.Cuts") (uuid "{uid}"))')
 text=text.rstrip();assert text.endswith(')');return text[:-1]+'\n'+'\n'.join(rows)+'\n)\n'

def go(inp,out,mode):
 assert inp.resolve()!=out.resolve() and not out.exists();b=k.LoadBoard(str(inp.resolve()));bs=boardpoly(b);edges=[d for d in b.GetDrawings() if d.GetLayer()==k.Edge_Cuts];assert len(edges)==len(bs.exterior.coords)-1 and all(d.GetShape()==k.SHAPE_T_SEGMENT for d in edges),'requires line-only input profile';needed,counts=constraints(b,bs)
 # Guard fillets during the search: expanding protected geometry then clipping to old shape does not waive any pre-existing overhang.
 shapes,p=in_outline_frame(bs,needed,mode=='angled');assert p.difference(bs).area<30
 with tempfile.TemporaryDirectory(dir=out.resolve().parent) as tmp:
  tmp=Path(tmp);mid=tmp/inp.name;mid.write_text(emit(inp.read_text(),shapes,len(edges)))
  for ext in ('.kicad_pro','.kicad_dru'):shutil.copyfile(inp.with_suffix(ext),mid.with_suffix(ext))
  rerun=k.LoadBoard(str(mid));actual=boardpoly(rerun);assert actual.symmetric_difference(p).area<.35,(actual.area,p.area);assert needed.difference(actual).area<.00001;assert not actual.buffer(-3).is_empty and actual.buffer(-3).geom_type=='Polygon','<6mm mechanical throat';rerun.BuildConnectivity();k.ZONE_FILLER(rerun).Fill(rerun.Zones());assert k.SaveBoard(str(mid),rerun);shutil.copyfile(mid,out)
 def summ(poly):return dict(area_mm2=round(poly.area,4),bounds_mm=poly.bounds,width_mm=round(poly.bounds[2]-poly.bounds[0],6),height_mm=round(poly.bounds[3]-poly.bounds[1],6),perimeter_mm=round(poly.length,4))
 return dict(input_sha256=hashlib.sha256(inp.read_bytes()).hexdigest(),output_sha256=hashlib.sha256(out.read_bytes()).hexdigest(),input=summ(bs),output=summ(actual),branch_method=mode,obligations=counts,protected_area_mm2=needed.area,obligation_bounds_mm=list(needed.bounds),fixed_obligation_width_lower_mm=round(needed.bounds[2]-needed.bounds[0],6),fixed_obligation_height_lower_mm=round(needed.bounds[3]-needed.bounds[1],6),removed_mm2=bs.difference(actual).area,added_concave_fillets_mm2=actual.difference(bs).area,native_primitives=len(shapes),nominal_fillet_radius_mm=1.,note='Topology check is not a stiffness analysis; unchanged mounts, static load/thermal and enclosure require qualification.')
if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('input',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--method',choices=['angled','rect'],default='angled');a=ap.parse_args();print(json.dumps(go(a.input,a.output,a.method),indent=2))

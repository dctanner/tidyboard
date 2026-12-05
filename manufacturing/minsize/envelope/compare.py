#!/usr/bin/env python3
"""Prove unchanged placement/routing/rule areas and six plotted reference changes vs exact parent input. No assumed Y mirroring of the source footprints; CAM uses Y up."""
import argparse,collections,hashlib,json,re,sys
from pathlib import Path
import pcbnew as k
from shapely import union_all,GeometryCollection,Point,LineString
from shapely.affinity import scale
from minimize import boardpoly,rectangle,mm
ROOT=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ROOT/'hardware/tidyboard/tools'),str(ROOT/'manufacturing/argo-process')]
from sexpr import load,kids,kid,dump,val
from plot_check import lookup,read_x2,geom,classify,profile

def invariant(path):
 tree=load(path);items=[]
 for r in tree[1:]:
  if isinstance(r,list) and r[0].startswith('gr_') and kids(r,'layer') and val(kid(r,'layer')[1])=='Edge.Cuts':continue
  if isinstance(r,list) and r[0]=='zone':r=[x for x in r if not isinstance(x,list) or x[0] not in ('filled_polygon','filled_areas_thickness')]
  items.append(hashlib.sha256(dump(r).encode()).hexdigest())
 return sorted(items)

def copper(path,layer):
 g=collections.defaultdict(list);signal=[]
 for obj,attr in read_x2(lookup(path,'*.'+layer)):
  n=(attr.get('.N') or ('?',))[0];p=geom(obj);g[n].append(p)
  if n.startswith(('USB','CTX','CRX','PCIE','HDMI')) and n.endswith(('_N','_P')):signal.append(p)
 return {n:union_all(v)for n,v in g.items()},signal

def no_time(f):return re.sub(r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d','<timestamp>',f.read_text())

def run(old,new,oldcam,cam):
 A=k.LoadBoard(str(old));B=k.LoadBoard(str(new));a=boardpoly(A);b=boardpoly(B);orig=invariant(old);assert orig==invariant(new),'non-edge/non-fill board primitive changed';sig=hashlib.sha256(''.join(orig).encode()).hexdigest();inspected=[]
 for ext in ('gto','gbo','gts','gbs','gtp','gbp'):
  f=lookup(cam,'*.'+ext);assert no_time(f)==no_time(lookup(oldcam,'*.'+ext)),f;inspected.append(f.name)
 for ext in ('PTH.drl','NPTH.drl'):
  f=lookup(cam,'*-'+ext);assert no_time(f)==no_time(lookup(oldcam,'*-'+ext)),f;inspected.append(f.name)
 layers={};all_hs=[];deltas=[];all_copper={};outside={};empty=GeometryCollection();pcb=scale(b,xfact=1,yfact=-1,origin=(0,0));seen=[]
 for layer in ('gtl','g1','g2','g3','g4','gbl'):
  before,hs=copper(oldcam,layer);after,_=copper(cam,layer);all_hs+=hs;diff={};edge=1000;outside[layer]=0.
  for n in sorted(before.keys()|after.keys()):
   q=before.get(n,empty);r=after.get(n,empty);ex=r.difference(pcb).area;outside[layer]+=ex;edge=min(edge,pcb.boundary.distance(r));X=q.difference(r);Y=r.difference(q)
   if X.area+Y.area>1e-5:diff[n]=dict(added_mm2=round(Y.area,6),removed_mm2=round(X.area,6));deltas.extend([X,Y]);seen.append((layer,n))
  all_copper[layer]=list(after.values());layers[layer]=dict(changed_nets=diff,native_chorded_min_edge_mm=round(edge,5));assert outside[layer]<1e-7 and edge>=.495,(layer,edge)
 ds=union_all(deltas);hs=union_all(all_hs);supports={};overhang={};thermal={}
 for f in B.GetFootprints():
  ref=f.GetReference();g=rectangle(f.GetBoundingBox(False,False));oldout=g.difference(a);newout=g.difference(b);assert newout.difference(oldout).area<.00001,(ref,'new overhang');
  if newout.area>1e-5:overhang[ref]=round(newout.area,4)
  if ref in ('U500','U510','Q201','Q202','Q900','U201','U401','U301','K301','D510','L510'):thermal[ref]=round(ds.distance(scale(g,xfact=1,yfact=-1,origin=(0,0))),3)
  if ref in ('H1','H2','H3','H4','MODULE1'):
   for i,p in enumerate(f.Pads()):
    ctr=Point(mm(p.GetPosition()));supports[f'{ref}.{i}']=dict(xy_mm=list(ctr.coords)[0],hole_mm=p.GetDrillSize().x/1e6,nearest_edge_rim_from_bore_mm=round(ctr.distance(b.boundary)-p.GetDrillSize().x/2e6,4))
 # Verify native ring vs actual X2 closed path using independently connected endpoints; arc discretization shall not silently turn into an open partial board.
 # KiCad 10 recomputes arc endpoints from rounded centres; check EVERY native
 # stroke has one and only one neighbour at each end within 12nm before join.
 from shapely.ops import polygonize
 import math
 paths=[];ends=[]
 for o,_ in read_x2(lookup(cam,'*.gm1')):
  ss=o.approximate(max_error=.0001) if type(o).__name__=='Arc' else [o];line=LineString([(ss[0].x1,ss[0].y1)]+[(x.x2,x.y2) for x in ss]);paths.append(line);ends.extend([line.coords[0],line.coords[-1]])
 gap=0
 for i,e in enumerate(ends):
  js=[j for j,t in enumerate(ends) if j!=i and math.dist(e,t)<.000012];assert len(js)==1,(e,js);j=js[0];d=math.dist(e,ends[j]);gap=max(gap,d)
  if d and j>i:paths.append(LineString([e,ends[j]]))
 rings=list(polygonize(paths));assert len(rings)==1 and pcb.symmetric_difference(rings[0]).area<.4
 for layer,gs in all_copper.items():
  d=min(g.distance(rings[0].boundary)for g in gs);layers[layer]['plotted_min_edge_mm']=round(d,6);assert d>=max(.5,B.GetDesignSettings().m_CopperEdgeClearance/1e6)-.00001,(layer,'real plotted edge clearance',d)
 hs_guard={str(r):round(ds.intersection(hs.buffer(r)).area,8) for r in (.20,.30,.50,1.,2.,3.)};assert hs_guard['0.3']==0
 return dict(input_sha256=hashlib.sha256(old.read_bytes()).hexdigest(),candidate_sha256=hashlib.sha256(new.read_bytes()).hexdigest(),non_edge_non_fill_object_count=len(orig),invariant_multiset_sha256=sig,identical_artwork_except_headers=inspected,max_plot_stroke_endpoint_delta_nm=round(gap*1e6,3),profile_true_plotted_area_mm2=round(rings[0].area,4),profile_true_plotted_length_mm=round(rings[0].length,4),layers=layers,changed_copper_min_distance_to_all_HS_pads_and_routes_mm=round(hs.distance(ds),4),changed_copper_union_area_within_HS_radius_mm2=hs_guard,thermal_body_to_plotted_change_mm=thermal,footprint_envelope_overhang_mm2=overhang,mounts=supports)
if __name__=='__main__':print(json.dumps(run(*[Path(x).resolve() for x in sys.argv[1:]]),indent=2))

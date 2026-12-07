"""Prove the actual FR mounting-side max body/leakage shadow on fresh signed copper, mask, paste and all plated/nonplated holes. No supplier pixels. --control must fail exclusion geometrically."""
import argparse,hashlib,json,sys,math
from pathlib import Path
import pcbnew as k,shapely as s,numpy as np
from shapely.affinity import rotate,translate
from PIL import Image
sys.path.insert(0,'manufacturing/argo-process');from plot_check import read_x2,geom,classify,lookup,ExcellonFile
ap=argparse.ArgumentParser();ap.add_argument('cam',type=Path);ap.add_argument('out',type=Path);ap.add_argument('--control',action='store_true');a=ap.parse_args();C=a.cam;O=a.out;O.mkdir(parents=True,exist_ok=True);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();reg=json.load((C/'register.json').open());b=C/'src/hardware/lowz-select/tidyboard.kicad_pcb';rev=h(b);assert reg['board_sha256']==rev;board=k.LoadBoard(str(b));f=board.FindFootprintByReference('C911');assert f.IsFlipped();p={q.GetNumber():q for q in f.Pads()};assert {n:q.GetNetname()for n,q in p.items()}=={'1':'SERVO_12V_SW','2':'GND'};xy=lambda q:(q.GetPosition().x/1e6,-q.GetPosition().y/1e6);mid=[sum(xy(q)[i]for q in p.values())/2 for i in (0,1)];rad=5.40;circle=s.Point(mid).buffer(rad,quad_segs=192);union=s.union_all;areas=lambda gs:round(union(gs).area,8);ff=C/'films';sha={};ly={};holes=[]
for ext in ('gbl','gtl','gbs','gts','gbp','g1','g2','g3','g4'):
 file=lookup(ff,'*.'+ext);sha[file.name]=h(file);assert sha[file.name]==reg['films_sha256'][file.name];ly[ext]=[(geom(o),classify(o),tuple(tags.get('.P',())),(tags.get('.N')or('',))[0],(tags.get('.P')or tags.get('.C')or('',))[0])for o,tags in read_x2(file)]
for name in ('PTH','NPTH'):
 file=lookup(ff,'*-'+name+'.drl');sha[file.name]=h(file);assert sha[file.name]==reg['films_sha256'][file.name];holes.extend((geom(o),name)for o in ExcellonFile.open(file).objects)
own={};dx={};apertures={};bad=[];copper=[];nets={};examples={}
for g,kind,pa,net,ref in ly['gbl']:
 w=g.intersection(circle)
 if w.is_empty:continue
 copper.append(w)
 if ref=='C911' and pa and kind=='pad':assert net==p[pa[1]].GetNetname();own[pa[1]]=g;continue
 bad.append(w);nets.setdefault((net,kind),[]).append(w)
assert set(own)==set(p);expected=[];matched=set();near=1e6
for key,q in p.items():
 x,y=xy(q);w,t=[v/1e6 for v in q.GetSize()];typ=q.GetShape();assert typ in (k.PAD_SHAPE_CIRCLE,k.PAD_SHAPE_ROUNDRECT) and w==t;rr=q.GetRoundRectCornerRadius()/1e6;pp=s.Point(x,y).buffer(w/2,quad_segs=192) if typ==k.PAD_SHAPE_CIRCLE else translate(rotate(s.box(-w/2+rr,-t/2+rr,w/2-rr,t/2-rr).buffer(rr,quad_segs=192),q.GetOrientationDegrees(),origin=(0,0)),x,y);expected.append(pp);delta=pp.symmetric_difference(own[key]).area;assert delta<.001,(key,delta);dx[key]=dict(net=q.GetNetname(),xy_native_mm=[x,-y],drill_mm=q.GetDrillSize().x/1e6,land_mm=w,film_vs_native_shape_difference_mm2=round(delta,8))
for g,name in holes:
 key=next((n for n,q in p.items()if g.centroid.distance(s.Point(xy(q)))<.001 and abs((g.bounds[2]-g.bounds[0])-q.GetDrillSize().x/1e6)<.002),None)
 if name=='PTH' and key:assert key not in matched;matched.add(key);continue
 near=min(near,circle.distance(g));bad.append(circle.intersection(g))
assert matched==set(p)
for ex in ('gbs','gbp'):
 oo=[];xx=[]
 for g,kind,pa,n,ref in ly[ex]:
  if g.intersects(circle):(oo if ref=='C911' else xx).append(g.intersection(circle))
 bad+=xx;apertures[ex]=dict(own_mm2=areas(oo),foreign_mm2=areas(xx));assert ex!='gbp' or areas(oo)==0
# Independently sample centered, signed circle against the two native land shapes. Drill voids are tested above, not rasterized as metal exceptions.
x,y=mid;X,Y=np.meshgrid(np.arange(x-rad+.0125,x+rad,.025),np.arange(y-rad+.0125,y+rad,.025));inside=s.contains_xy(circle,X,Y);lit=s.contains_xy(union(copper),X,Y);native_wrong=inside&(lit!=s.contains_xy(union(expected),X,Y));landpix=s.contains_xy(union(list(own.values())),X,Y);edge=inside&(landpix!=s.contains_xy(union(expected),X,Y));edge_distance=float(np.max(s.distance(s.points(X[edge],Y[edge]),union(expected).boundary))) if np.any(edge)else 0.;assert edge_distance<.0002,edge_distance;wrong=inside&(lit!=landpix);pix=int(wrong.sum());im=np.where(wrong,255,np.where(inside,np.where(lit,160,52),0)).astype('uint8');imfile=O/'FR-shadow.png';Image.fromarray(im[::-1]).save(imfile);area=areas(bad);ok=area<1e-7 and pix==0;adj={}
for ex,ref in [('gtl','g1'),('gbl','g4')]:
 ground=union([g for g,_,_,n,_ in ly[ref]if n=='GND']);adj[ex]={}
 for n in ('USB30_D_P','USB30_D_N','S_ISP','S_ISN'):
  metal=union([g for g,kind,_,nn,_ in ly[ex]if nn==n and kind=='track']);adj[ex][n]=dict(track_wkb_sha256=hashlib.sha256(metal.normalize().wkb).hexdigest(),void_projection_mm2=round(metal.difference(ground).area,7))
j=dict(board_sha256=rev,pass_exclusion=ok,source='EEUFR1E102 FR-A D10 +/-0.5, Panasonic Safety Precautions circuit board design; max radius 5.25 + .15 mm placement/radial allowance. Only own two PTH terminal lands and drill barrels allowed in wetted B.Cu circle. Opposite face and buried nets are not surface wiring.',center_native_mm=[x,-y],radius_mm=rad,signed_terminals=dx,own_holes=len(matched),nearest_foreign_drill_boundary_mm=round(near,6),wrong_body_samples=pix,total_body_samples=int(inside.sum()),raw_native_vs_all_copper_disagreements=int(native_wrong.sum()),own_native_vs_plotted_arc_edge_samples=int(edge.sum()),max_disagreement_to_analytic_land_edge_mm=edge_distance,wrong_union_mm2=area,nonterminal_copper_by_net_kind_mm2={n+' '+kind:areas(g)for (n,kind),g in sorted(nets.items())if areas(g)>1e-7},mask_paste=apertures,opposite_mask_opening_mm2=areas([g.intersection(circle)for g,*_ in ly['gts']if g.intersects(circle)]),opposite_foil_nets=sorted({n for g,_,_,n,_ in ly['gtl'] if n and g.intersection(circle).area>1e-6}),signed_outer_tracks_and_return=adj,private_FR_bitmap_sha256=h(imfile),films=sha);(O/'fr-films.json').write_text(json.dumps(j,indent=2)+'\n');print(rev,ok,pix,area,dx);assert ok==(not a.control)

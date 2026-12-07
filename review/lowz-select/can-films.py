"""Signed X2 overlay for Panasonic regular D/D8 hybrid cans; manufacturer input bounds, actual plotted copper/mask/paste/drills. Does not require or publish supplier pixels. Use --control for old bad native, never to certify it."""
import argparse,collections,hashlib,json,sys,math
from pathlib import Path
import pcbnew as k,shapely as s
from shapely.affinity import translate
from shapely.geometry import box
from PIL import Image,ImageDraw
sys.path.insert(0,'manufacturing/argo-process');from plot_check import read_x2,geom,classify,lookup,ExcellonFile
arg=argparse.ArgumentParser();arg.add_argument('cam',type=Path);arg.add_argument('output',type=Path);arg.add_argument('--control',action='store_true');a=arg.parse_args();C=a.cam;film=C/'films';O=a.output;O.mkdir(exist_ok=True,parents=True);h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();reg=json.load((C/'register.json').open());B=C/'src/hardware/lowz-select/tidyboard.kicad_pcb';rev=h(B);assert rev==reg['board_sha256'];br=k.LoadBoard(str(B));refs=['C510','C560','C526','C561'];layers={};sha={};holes=[]
for ext in ('gtl','gbl','gts','gbs','gtp','gbp','g1','g2','g3','g4'):
 p=lookup(film,'*.'+ext);sha[p.name]=h(p);assert sha[p.name]==reg['films_sha256'][p.name];rows=[]
 for o,attr in read_x2(p):rows.append((geom(o),classify(o),(attr.get('.P') or attr.get('.C') or ('',))[0],(attr.get('.N') or ('',))[0],tuple(attr.get('.P',()))))
 layers[ext]=rows
for typ in ('PTH','NPTH'):
 p=lookup(film,'*-'+typ+'.drl');sha[p.name]=h(p);assert sha[p.name]==reg['films_sha256'][p.name];holes.extend((geom(o),typ)for o in ExcellonFile.open(p).objects)
sites={};v=lambda g:round(g.area,7);areas=lambda gs:v(s.union_all(gs));sides=[('gtl','gts','gtp'),('gbl','gbs','gbp')];centres={};area_bad=0
for r in refs:
 f=br.FindFootprintByReference(r);x,y=f.GetPosition();x/=1e6;y/=-1e6;centres[r]=[x,-y];z=box(x-3.50,y-3.50,x+3.50,y+3.50);own=not not f.IsFlipped();cu,mask,paste=sides[own];rows=layers[cu];pads=dict((pa[1],g) for g,kind,rr,n,pa in rows if rr==r and pa);assert pads.keys()=={'1','2'};sx,sy=f.FindPadByNumber('1').GetPosition();dx,dy=sx/1e6-x,sy/-1e6-y;orient='X' if abs(dx)>abs(dy)else 'Y';leads=(box(x-4,y-.475,x+4,y+.475)if orient=='X'else box(x-.475,y-4,x+.475,y+4));zone=z.union(leads);land=s.union_all(list(pads.values()));other=[];illegal=[];via=[];padrows=[];foreign=[];kinds=collections.defaultdict(list)
 for g,kind,rr,n,pa in rows:
  if not g.intersects(zone):continue
  w=g.intersection(zone);kinds[kind].append(w)
  if kind=='via':via.append(w)
  if rr==r and pa:padrows.append(w);continue
  # Under can/base, ban ALL route/fill, not just different-net copper. In the lead strip outside it, allow only attached own terminal copper of same net, INSIDE the own land. Never permit foreign terminal/hole/via.
  u=g.intersection(z);other.append(u)
  matching=s.union_all([pads[num]for num in pads if f.FindPadByNumber(num).GetNetname()==n]);bad=g.intersection(zone.difference(z)).difference(matching) if kind not in ('pad','via') else g.intersection(zone.difference(z));illegal.append(bad)
  if w.area>1e-8:foreign.append((kind,rr,n,round(u.area,6),round(bad.area,6)))
 def apertures(ext):
  rr=layers[ext];own=s.union_all([g for g,_,ref,_,_ in rr if ref==r]);others=s.union_all([g for g,_,ref,_,_ in rr if ref!=r and g.intersects(zone)]);return dict(own_open_mm2=v(own.intersection(zone)),other_open_mm2=v(others.intersection(zone))),others
 m,om=apertures(mask);p,op=apertures(paste);dh={typ:areas([g.intersection(zone) for g,t in holes if typ==t and g.intersects(zone)])for typ in ('PTH','NPTH')};near=min(g.distance(zone)for g,t in holes);bad=s.union_all(other+illegal+[om.intersection(zone),op.intersection(zone)]+[g.intersection(zone)for g,t in holes if g.intersects(zone)]);area_bad+=bad.area
 # Opposite foil is not the wetted face; register it explicitly. Drills are global, not just those tented on this side.
 opp=sides[not own][0];oppnets=sorted({n for g,kind,rr,n,pa in layers[opp] if n and g.intersection(z).area>1e-6});oppmask=sides[not own][1];omp=areas([g.intersection(zone)for g,*_ in layers[oppmask] if g.intersects(zone)]);fmt=lambda p:round(float(p),6)
 # Independently sample final dark copper against signed native geometry, 25 µm interior grid; PNG overlay is scratch-only. This also catches an unlabeled object masquerading as a pad.
 nat=[]
 for pp in f.Pads():
  assert pp.GetShape()==k.PAD_SHAPE_ROUNDRECT;rad=pp.GetRoundRectCornerRadius()/1e6;w,h0=[v/1e6 for v in pp.GetSize()];px,py=pp.GetPosition();from shapely.affinity import rotate
  nat.append(translate(rotate(box(-w/2+rad,-h0/2+rad,w/2-rad,h0/2-rad).buffer(rad,quad_segs=128),pp.GetOrientationDegrees(),origin=(0,0)),px/1e6,-py/1e6))
 expected=s.union_all(nat);delta=land.symmetric_difference(expected);assert delta.area<.001,(r,delta.area);allcu=s.union_all([g.intersection(zone)for g,kind,rr,n,pa in rows if g.intersects(zone)]);xs=__import__('numpy').arange(x-3.5+.0125,x+3.5,.025);ys=__import__('numpy').arange(y-3.5+.0125,y+3.5,.025);X,Y=__import__('numpy').meshgrid(xs,ys);pix=s.contains_xy(allcu,X,Y);wrong=pix!=s.contains_xy(expected,X,Y);pixels=int(wrong.sum());area_bad+=pixels*.000625
 im=Image.fromarray((pix.astype('uint8')*155+35)).convert('RGB');im.paste((255,25,25),(0,0,im.width,im.height),Image.fromarray(wrong.astype('uint8')*255));im=im.transpose(Image.Transpose.FLIP_TOP_BOTTOM);fn=O/(r+'-leakage.png');im.save(fn)
 sites[r]=dict(face=cu,native_xy_mm=[x,-y],lead_axis=orient,protected_body_mm2=v(z),extra_lead_strips_mm2=v(zone.difference(z)),film_net_and_terminal={pa[1]:n for _,_,rr,n,pa in rows if rr==r and pa},inside_body_nonterminal_cu_mm2=areas(other),illegal_lead_cu_mm2=areas(illegal),via_land_mm2=areas(via),surface_mask=m,surface_paste=p,drill_overlap_mm2=dh,nearest_drill_boundary_mm=fmt(near),opposite_face_nets_under_body=oppnets,opposite_mask_opening_mm2=omp,foreign_objects=foreign,body_pixels=int(pix.size),wrong_body_pixels=pixels,native_vs_X2_own_land_symdiff_mm2=v(delta),private_body_bitmap_sha256=h(fn));
# Entire Kelvin traces: signed plot lengths and copper of nearest reference plane, not just a line between two terminals. Surface (B.Cu to In4, F.Cu to In1); native via transitions separately captured. Report plane voids rather than assume perfection.
flat={ext:s.union_all([g for g,_,_,n,_ in layers[ext] if n=='GND'])for ext in ('g1','g4')};kelvin={}
for n in ['S_ISN','S_ISP','USB30_D_N','USB30_D_P']:
 kelvin[n]={}
 for ext,ref in [('gtl','g1'),('gbl','g4')]:
  gg=s.union_all([g for g,kind,rr,nn,pa in layers[ext]if nn==n and kind=='track']);kelvin[n][ext]=dict(plotted_track_area_mm2=v(gg),signed_track_geometry_sha256=hashlib.sha256(gg.normalize().wkb).hexdigest(),missing_adjacent_ground_area_mm2=v(gg.difference(flat[ref])))
local={}
if not a.control:
 for key,ext,n,points,adj in [('C560_inner_feed','g2','+PACK_RUN',[(174.97,107.25),(172.06,106.93),(166.14,110.29),(162.78,117.33),(162.3,117.56)],'g1'),('USB30_D_P_changed','gtl','USB30_D_P',None,'g1'),('USB30_D_N_changed','gtl','USB30_D_N',None,'g1')]:
  if points is None:
   sign=1 if n.endswith('P')else -1;d=.1625*sign;y0=135.011+d;points=[(147.296138,y0),(147.55-d/3,y0),(148.75-d/3,y0+.9),(156.5+d/3,y0+.9),(157.7+d/3,y0),(157.96298,y0)]
  line=s.LineString([(vx,-vy)for vx,vy in points]);alln=s.union_all([g for g,kind,rr,nn,pa in layers[ext]if nn==n and kind=='track']);assert line.difference(alln).length<.0001;local[key]=dict(film=ext,net=n,reference_film=adj,registered_route_mm=round(line.length,6),adjacent_ground_missing_centerline_mm=round(line.difference(flat[adj]).length,6),both_ends_native_mm=[points[0],points[-1]])
j=dict(board_sha256=rev,local_return_projection=local,passed=area_bad<1e-7,surface_rule='D/D8 max 6.8 square base and Dmax 6.8; +0.10 placement/side. Hmax 7.8/Wmax .75: external terminal projections extend to +/-4.0 and +/-0.475. Body: no conductors except the two actual solder lands. Extended leads: same-net toe feeds only on own lands. No drill, via, foreign paste or mask opening in either region.',scope='Mounted outer layer; all registered PTH/NPTH/slots. Opposite face reported, buried layers not a leak path. Static, not physical contamination or electrolytic life qualification.',films=sha,sites=sites,kelvin_and_host_pair=kelvin);(O/'can-films.json').write_text(json.dumps(j,indent=2)+'\n');print(rev,'pass?',j['passed'],[(r,d['wrong_body_pixels'],d['inside_body_nonterminal_cu_mm2'],d['illegal_lead_cu_mm2'])for r,d in sites.items()]);assert j['passed']==(not a.control)

"""Independently compare signed plotted G/D/S lands and paste aperture geometry to TI SLPS488B p9 (printed D to left, G upper right; convert to physical-pin-1 NW). This tests both faces, not merely ID labels."""
from pathlib import Path
import hashlib,json,sys
import shapely as s
from shapely.affinity import rotate,scale,translate
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'manufacturing/argo-process'));from plot_check import read_x2,geom
W=Path(sys.argv[1]);A=json.loads((W/'fit2/items.json').read_text());films=W/'cam2/films';poses=json.loads((Path(__file__).parent/'poses.json').read_text());out={};
def rect(cx,cy,w,h):return s.box(cx-w/2,cy-h/2,cx+w/2,cy+h/2)
# Direct working frame from p9 of the data sheet (p5/4 at negative Y, p8/1 at positive Y).
ys=[(i-1.5)*1.27 for i in range(4)];lg=[rect(2.770,ys[0],1.372,.710)];ls=[rect(2.770,y,1.372,.710) for y in ys[1:]];ld=[s.box(-2.866,-2.260,.984,2.260),*[rect(-3.161,y,.590,.710) for y in ys]];paste=[*[rect(-2.910,y,.766,.508) for y in ys],*[rect(2.757,y,1.072,.562) for y in ys],*[rect(x,y,1.294,.746) for x in [-1.594,.050] for y in [-1.569,-.523,.523,1.569]]]
for side,cu,stencil in [('Top Layer','gtl','gtp'),('Bottom Layer','gbl','gbp')]:
 data=read_x2(next(films.glob('*.'+cu)));paste_objs=[geom(o) for o,a in read_x2(next(films.glob('*.'+stencil)))];
 for ref,(rot,x,y) in poses.items():
  if ref in ('Q101','Q102'):continue
  if A['items'][ref]['bottom']!=(side=='Bottom Layer'):continue
  def plot(g):return translate(rotate(scale(g,xfact=-1,yfact=-1 if side=='Bottom Layer' else 1,origin=(0,0)),rot,origin=(0,0)),x,-y)
  obs={pin:s.union_all([geom(o) for o,a in data if (p:=a.get('.P')) and p[:2]==(ref,pin)]) for pin in ['1','2','3']};expected={'1':plot(s.union_all(lg)),'2':plot(s.union_all(ld)),'3':plot(s.union_all(ls))};errors={n:expected[n].hausdorff_distance(g) for n,g in obs.items()};assert max(errors.values())<.001,(ref,errors)
  win=plot(rect(0,0,7.0,4.64));pa=s.union_all([g for g in paste_objs if win.covers(g.centroid)]);pe=plot(s.union_all(paste));err=pa.hausdorff_distance(pe);assert err<.001,(ref,err);out[ref]={'GDS_signed_land_error_mm':errors,'paste_hausdorff_mm':err,'stencil_open_mm2':pa.area,'gate_center_plot_mm':[expected['1'].centroid.x,expected['1'].centroid.y]}
assert set(out)=={'Q201','Q202','Q301'};import subprocess
ch=json.loads(subprocess.check_output([sys.executable,'review/charge-pair/land.py',str(W/'cam2')]));assert ch['board']==A['board_sha256'] and set(ch['sites'])=={'Q101','Q102'};print(json.dumps({'board':A['board_sha256'],'drawing':'SLPS488B p9 for three Q5Bs; AN826 72597 p7 for two SiSS76LDNs','sites':out|ch['sites']},indent=1))

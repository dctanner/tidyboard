"""Check actual attributed X2 copper, mask and stencil against independently
transcribed AN826 / drawing 63919 orientation. Front only. Signed signed pin 4
must be SW in untwisted native top view; footprint silkscreen witness NW.
"""
from pathlib import Path
import sys,hashlib,json
import shapely as s
from shapely.affinity import translate,rotate
R=Path.cwd();sys.path.insert(0,str(R/'manufacturing/argo-process'));from plot_check import geom,read_x2
W=Path(sys.argv[1]);design=Path(sys.argv[2])if len(sys.argv)>2 else R/'hardware/lowz-select/tidyboard.kicad_pcb';reg=json.load((W/'register.json').open());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert reg['board_sha256']==sha(design)
def get(ext):
 p,=(W/'films').glob('*.'+ext);assert reg['films_sha256'][p.name]==sha(p);return [(geom(o),a)for o,a in read_x2(p)]
cu=get('gtl');mask=get('gts');pst=get('gtp');out={}
# mm, film top-view/cartesian. Rectangle list from doc 72597 (dimensions rounded individually in vendor table).
y=[.990,.330,-.330,-.990];rec=lambda x,y,w,h:s.box(x-w/2,y-h/2,x+w/2,y+h/2)
P={'1':[rec(-1.435,y[-1],.990,.405)],'3':[rec(-1.435,y[i],.990,.405)for i in range(3)],'2':[rec(.5575,0,1.725,2.235),*[rec(1.55,z,.760,.405)for z in y]]};stencil=P['1']+P['3']+[rec(1.69,z,.40,.32)for z in y]+[rec(x,z,.72,.94)for x in (.14,.975)for z in (-.54,.54)]
for r,(deg,x,y0,dnet) in {'Q101':(-90,118.83237,170.20,'/battery/ADAPTER'),'Q102':(90,116.97712,161.72,'/battery/ACP')}.items():
 def toplot(g):return translate(rotate(g,deg,origin=(0,0)),x,-y0)
 measured={};nets={};err={}
 for n,net in {'1':'/battery/AC_GATE','2':dnet,'3':'/battery/AC_SOURCE'}.items():
  ps=[(v,a) for v,a in cu if a.get('.P',())[:2]==(r,n)];assert {a['.N'][0]for _,a in ps}=={net};q=s.union_all([v for v,_ in ps]);exp=toplot(s.union_all(P[n]));err[n]=q.hausdorff_distance(exp);assert err[n]<.001,(r,n,err);nets[n]=net;measured[n]=q
 win=toplot(rec(0,0,4.1,2.8));pe=toplot(s.union_all(stencil));po=s.union_all([v for v,_ in pst if win.covers(v.centroid)]);me=s.union_all(list(measured.values()));mo=s.union_all([v for v,a in mask if a.get('.C')==(r,)]);ae=po.hausdorff_distance(pe);am=mo.hausdorff_distance(me);assert max(ae,am)<.001,(r,ae,am);assert len(po.geoms)==12;out[r]=dict(xy_mm=[x,y0],rotation=deg,net=nets,GDS_hausdorff_mm=err,mask_hausdorff_mm=am,paste_hausdorff_mm=ae,open_paste_mm2=po.area,paste_count=len(po.geoms),G_xy_film_mm=list(measured['1'].centroid.coords[0]))
print(json.dumps(dict(board=reg['board_sha256'],drawing='77631 / 63919 signed case + AN826 doc 72597 p7, unsigned pad sizes alone do not suffice',sites=out),indent=1))

"""Whole-board loaded host FEM on physical Mobile-7A artwork; no port or accessory silently de-rated."""
from pathlib import Path
import sys,json,gzip,itertools
D=Path(__file__).resolve().parent;R=D.parents[1];sys.path.insert(0,str(R/'manufacturing/size25/power'))
mode,src,out=sys.argv[1:4]
if mode=='export':
 import host_copper as h
 h.export(src,out,nets=h.NETS|{'FIVE_IN'},terminal_refs={'J611','J530','U500','U941','R936','U530','U22','U12','CN1','CN2','J102','J101','U11','J800','R921','U510','TP901','Q202'});sys.exit()
import host_fem as h
area=float(sys.argv[4]);d=json.load(gzip.open(src));orig=h.triangle.triangulate;h.triangle.triangulate=lambda inputs,opts:orig(inputs,opts+'q8');K,p=h.assemble(d,area);rows=[]
for name,i5,im in [('usb7',7,1.4),('mobile4.5',4.5,2.5),('full8.5',8.5,2),('stress5cm',8.5,2)]:
 for phase,m in [('host_only',0),('steady',im),('brief',2 if name=='usb7' else 3)]:
  ground=[] if phase=='host_only' else [('J800.1','U510.9',m),('R921.2','U510.9',.045),('U510.9','Q202.3',(m+.045)*12.25/9.7/.85),('U500.3','Q202.3',i5*5.25/9.7/.85),('TP901.1','Q202.3',.04)]
  for o in itertools.product(range(2),repeat=2):
   v=h.solve(K,p,d,80,o,4.96,50,.9,name!='stress5cm',ground,True,mobile=name,uncut_control='--uncut-control' in sys.argv[5:]);rows.append(dict(mode=name,phase=phase,**v));print(name,phase,o,v['J530_V'],v['J611_V'],flush=True)
Path(out).write_text(json.dumps({'board_sha256':d['sha256'],'mesh_area_mm2':area,'rows':rows},indent=1)+'\n')

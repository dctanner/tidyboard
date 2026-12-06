"""Actual X2 + Excellon; vertical reference overlap on outer & internal routed differential nets. Not impedance, current, or heat rise."""
from pathlib import Path
import sys,os,json,math,collections,pcbnew as k
import shapely as sh,numpy as np
from gerbonara import ExcellonFile
from gerbonara.utils import MM
from cam_audit import shape
R=Path.cwd();sys.path.insert(0,str(R/'manufacturing/si'));from artwork import layer
O=Path(os.environ['TMPDIR']);W=Path(os.environ.get('CORE8_EVIDENCE',O/'actual')); C=W/'films';S=Path(os.environ.get('CORE8_PROJECT',O/'project'))/'tidyboard.kicad_pcb';b=k.LoadBoard(str(S));layers={e:layer(C,e) for e in ('gtl','g1','g2','g3','g4','g5','g6','gbl')}; holes=sh.union_all([shape(q) for f in C.glob('*.drl') for obj in ExcellonFile.open(f).objects for q in obj.to_primitives(MM)]);report={};
for e,ref in [('gtl','g1'),('g2','g1'),('g3','g4'),('gbl','g6')]:
 other=layers[ref][0]['GND'].difference(holes);re={}
 for n,lines in layers[e][2].items():
  if not n.endswith('_P'):continue
  mate=layers[e][2].get(n[:-1]+'N',[]);m=sh.union_all([l for l,_ in mate]);total=covered=pair=0.;widths=collections.defaultdict(float);pitch={}
  for l,w in lines:
   total+=l.length;covered+=l.intersection(other).length;widths[w]+=l.length;steps=max(1,math.ceil(l.length/.1));pts=sh.line_interpolate_point(l,(np.arange(steps)+.5)*l.length/steps);dist=sh.distance(pts,m);near=(dist-w<.28)&(dist-w>.08);pair+=l.length/steps*np.count_nonzero(near)
  re[n]=dict(positive_planar_mm=total,ref_GND_projection_mm=covered,mate_edge_gap_0p08_to_0p28_mm=pair,positive_width_lengths_mm={str(k):v for k,v in widths.items()})
 report[e+' over '+ref]=re
thermal={}
for r,n in [('U510','+PACK_RUN'),('U500','+5V'),('Q201','/battery/FET_D'),('Q202','GND'),('U101','GND'),('Q900','+PACK_RUN'),('U905','SERVO_12V_SW')]:
 p=b.FindFootprintByReference(r).GetPosition();g=sh.Point(p.x/1e6,-p.y/1e6).buffer(5,quad_segs=64);thermal[r]=dict(net=n,finished_copper_mm2_inside_R5={e:round(obj[0].get(n,sh.GeometryCollection()).difference(holes).intersection(g).area,4) for e,obj in layers.items()})
report['local_copper_not_temperature']=thermal;(W/'sections8.json').write_text(json.dumps(report,indent=1)+'\n')

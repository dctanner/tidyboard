"""Compare both service faces at the same F201 land rectangle. Measure other real
installed solids against an explicit insulated puller allowance, not a center ray.
The 247+CM5 manifest fits the Keystone holder ONLY. State separate blade envelope.
"""
from pathlib import Path
import sys,json,csv,hashlib
from build123d import import_step,Box,Pos,Align
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
W=Path(sys.argv[1]);cov=json.load(open(W/'coverage.json'));proof=json.load(open(W/'native-proof.json'));assert proof['board_sha256']==cov['board_sha256'];rows={r['ref']:r for r in csv.DictReader((W/'per-ref.csv').open())};r=rows['F201'];back=r['side']=='bottom';assert back;cx,cy=169.75,170.95; # native four fixed through-pad centres at y165.99/175.91 and x168.05/171.45
model=[(p,p.bounding_box())for p in import_step(str(W/'native-all.step')).children];assert len(model)==248
out=dict(board_sha256=cov['board_sha256'],overlay_sha256=cov['assembled_sha256'],source='Littelfuse MINI blade 0297015.WXNV drawing C151095 PDF sha256 cfd43f753274bc97a027685b0a8a2867969272113cc8d41980242a1a949c2e9f: 10.9 long x 3.8 thick x 8.8 body + 7.5 blade (16.3 overall). Keystone 3568 fitted-source holder; actual insertion engagement/stack not measured.',centre_xy_mm=[cx,cy],service_envelope='12 x 18 mm straight tool from holder rim outward ; explore a slim 8 x 17 tool separately; no assumed human finger or unlimited cable space. 25 mm free stroke after conservative blade outer end.',holder_height_mm=7.37,conservative_insert_height_above_holder_mm=16.3,tests=[])
for side in ('top','bottom'):
 for width,length in ((12,18),(8,17)):
  seat=1.5534 if side=='top' else -.085; rim=seat+(1 if side=='top' else -1)*7.37; blade_bound=rim+(1 if side=='top' else -1)*16.3; toolend=blade_bound+(1 if side=='top' else -1)*25;lo=[cx-width/2,-cy-length/2,min(rim,toolend)];hi=[cx+width/2,-cy+length/2,max(rim,toolend)];tool=Pos(*lo)*Box(*[h-l for l,h in zip(lo,hi)],align=(Align.MIN,)*3);hits=[];count=0
  for obj,bb in model:
   if 'Fuseholder_Blade_Mini' in obj.label:continue
   if not all(min(hi[i],list(bb.max)[i])-max(lo[i],list(bb.min)[i])>.0001 for i in range(3)):continue
   count+=1;cm=BRepAlgoAPI_Common(tool.wrapped,obj.wrapped);assert cm.IsDone();prop=GProp_GProps();BRepGProp.VolumeProperties_s(cm.Shape(),prop,True);vol=abs(prop.Mass());
   if vol>1e-5:hits.append(dict(catalog_occurrence=obj.label,placement_xyz_mm=list(obj.location.position),common_mm3=round(vol,5)))
  out['tests'].append(dict(face=side,tool_xy=[width,length],holder_rim_z=rim,conservative_blade_top_z=blade_bound,tool_outer_z=toolend,other_aabb_candidates=count,intersections=hits))
print(json.dumps(out,indent=2))

"""Fixture-only mated Type-C sensitivity: actual public connector plug solid, native loaded connector solids, both USB hosts concurrently. Mechanical family proxy is explicitly NOT a guaranteed mated harness. Private only."""
import hashlib,json,math,sys
from pathlib import Path
from build123d import import_step,Axis
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
W=Path(sys.argv[1]);out=Path(sys.argv[2]);s=json.load((W/'solid.json').open());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();f=Path('/usr/share/kicad/3dmodels/Connector_USB.3dshapes/USB_C_Plug_ShenzhenJingTuoJin_918-118A2021Y40002_Vertical.step');step=W/'native-all.step';assert H(step)==s['step_sha256'];p=import_step(str(f));assert len(p.solids())==1;bb=s['boxes'];ports={};bo=lambda q:(tuple(q.bounding_box().min),tuple(q.bounding_box().max));hit=lambda a,b:all(min(a[1][i],b[1][i])-max(a[0][i],b[0][i])>1e-5 for i in range(3))
for o in import_step(str(step)).children:
 a=bo(o)
 for r in ['J530','J611','J610']:
  if max(abs(x-y)for b,c in zip(a,bb[r]) for x,y in zip(b,c))<.0005:ports[r]=o
assert len(ports)==3;rows=[];height={r:bb[r][1][2]-1.59 for r in ports};
for r in ['J530','J611','J610']:
 a,b=bb[r];h=height[r];# register to centre of shell width, at nose plane, using 3.18mm outer height as nominal USB-C centre estimate, not a connector tolerance.
 if r=='J530':q=p.rotate(Axis.Y,-90);mouth=(b[0],(a[1]+b[1])/2,h);u=(-1,0,0)
 elif r=='J610':q=p.rotate(Axis.Y,90);mouth=(a[0],(a[1]+b[1])/2,h);u=(1,0,0)
 else:q=p.rotate(Axis.Z,90).rotate(Axis.X,90);mouth=((a[0]+b[0])/2,b[1],h);u=(0,-1,0)
 for depth,dz in [(0,0),(3,0),(6.2,0),(6.6,0),(6.6,-.1),(6.6,.1)]:
  pl=q.translate(tuple(m+(depth-7.2)*v+(dz if i==2 else 0)for i,(m,v)in enumerate(zip(mouth,u))));bounds=bo(pl);neighbors=[n for n,ab in bb.items() if n!=r and hit(ab,bounds)];common=0
  for solid in ports[r].solids():
   if not hit(bo(solid),bounds):continue
   cm=BRepAlgoAPI_Common(pl.wrapped,solid.wrapped);assert cm.IsDone();props=GProp_GProps();BRepGProp.VolumeProperties_s(cm.Shape(),props,True);common+=abs(props.Mass())
  rows.append(dict(ref=r,depth_mm=depth,vertical_sensitivity_mm=dz,plug_bounds=bounds,other_fitted_body_AABB_overlaps=neighbors,nominal_mate_common_mm3=round(common,6),registration_mouth=mouth))
active=[t for t in rows if t['depth_mm']==6.6 and t['vertical_sensitivity_mm']==0];assert not any(hit(a['plug_bounds'],b['plug_bounds']) for i,a in enumerate(active)for b in active[:i]);out.write_text(json.dumps(dict(native=s['native_sha256'],step=s['step_sha256'],plug=f.name,plug_sha256=H(f),all_3_plug_pairs_disjoint=True,rows=rows,limits='JingTuoJin vertical bare PCB plug only: not a cable boot. Mated source power/blade contacts intentionally touch; simplified rigid models can overlap at compliant terminals or shell, so nonzero mating volumes are not seating/force certification. XY boot/grip checked separately. Actual cable/boot, Z throat, strain, latch, insertion stop and cycles need physical review.'),indent=2)+'\n')

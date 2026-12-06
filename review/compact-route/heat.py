"""Per-footprint own-net heat-spreading area on compiled six foils, both drills
subtracted. Geometry proxy only: not a temperature or component SOA inference.
"""
import sys,hashlib,json
from pathlib import Path
import pcbnew as k,shapely as s
from gerbonara import ExcellonFile
from gerbonara.utils import MM
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'manufacturing/si'),str(R/'hardware/tidyboard/tools')];from artwork import layer;from cam_audit import shape
B,W=map(Path,sys.argv[1:]);b=k.LoadBoard(str(B.resolve()));F={f.GetReference():f for f in b.GetFootprints()};assert 'F201' not in F;layers=['gtl','g1','g2','g3','g4','gbl'];planes={l:layer(W,l)[0] for l in layers};dr=s.union_all([shape(p)for f in W.glob('*.drl')for o in ExcellonFile.open(f).objects for p in o.to_primitives(MM)]);out={}
for r in 'U101 U201 Q101 Q102 L101 R105 R116 K301 R301 D301 Q201 Q202 R201 Q301 Q900 F500 U500 U510 L510 R510 U905 R921 D902 U530 U12'.split():
 f=F[r];bb=f.GetBoundingBox(False,False);g=s.box(bb.GetLeft()/1e6-1,-bb.GetBottom()/1e6-1,bb.GetRight()/1e6+1,-bb.GetTop()/1e6+1);g=g.difference(dr);N={p.GetNetname() for p in f.Pads() if p.GetNetname()};row={n:[round(planes[l][n].intersection(g).area,5) if n in planes[l] else 0. for l in layers]for n in sorted(N)};out[r]=dict(surviving_mm2_by_net=row,all_six_mm2=round(sum(sum(x)for x in row.values()),5),mounted_face_mm2=round(sum(x[5 if f.IsFlipped() else 0]for x in row.values()),5))
print(json.dumps(dict(sha256=hashlib.sha256(B.read_bytes()).hexdigest(),window='native part bbox + 1 mm; package nets only after removal of PTH and NPTH holes',layers=layers,parts=out),indent=2))

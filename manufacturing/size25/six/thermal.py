"""Per-layer, actual X2 same-net spread and physical via population beneath the
nominal footprint + 1mm perimeter of each high-dissipation component. Compares at
component-local positions, including F201's side change. Area != temperature / SOA.
"""
import sys,json,hashlib
from pathlib import Path
import pcbnew as k
import shapely as s
from shapely import box,Point,union_all
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R/'manufacturing/si'));from artwork import layer
B,D=map(Path,sys.argv[1:3]);b=k.LoadBoard(str(B));F={f.GetReference():f for f in b.GetFootprints()};layers='gtl g1 g2 g3 g4 gbl'.split();art={l:layer(D,l)[0] for l in layers};res={};
for ref in 'U101 U201 Q101 Q102 L101 R105 R116 F201 K301 Q201 Q202 R201 Q301 Q900 F500 U500 U510 L510 R510 U905 R921 D902 U530 U12'.split():
 f=F[ref];bb=f.GetBoundingBox(False,False);region=box(bb.GetLeft()/1e6-1,-bb.GetBottom()/1e6-1,bb.GetRight()/1e6+1,-bb.GetTop()/1e6+1);nets={p.GetNetname() for p in f.Pads() if p.GetNetname()};res[ref]=dict(face='B' if f.IsFlipped() else 'F',window_mm2=region.area,assigned_nets={n:[round(art[l][n].intersection(region).area,5) if n in art[l] else 0. for l in layers] for n in sorted(nets)},through_vias_in_window=sum(1 for v in b.GetTracks() if isinstance(v,k.PCB_VIA) and region.covers(Point(v.GetX()/1e6,-v.GetY()/1e6))))
print(json.dumps(dict(board_sha256=hashlib.sha256(B.read_bytes()).hexdigest(),layer_order=layers,window_policy='native body+lands envelope, expanded 1mm; raw metal films, barrel count separately; not net-current-density, junction model or global connected thermal area',components=res),indent=2))

"""Measure actual X2 metal, plane projection after all drill apertures and local route crossings.
No impedance/simulated eye claim. Use independently reconstructed CAM for electrical identity.
"""
from pathlib import Path
import math,sys,json,hashlib,collections
R=Path(__file__).resolve().parents[3];sys.path.insert(0,str(R/'manufacturing/si'));sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from artwork import layer
from gerbonara import ExcellonFile
from gerbonara.utils import MM
from cam_audit import shape
import pcbnew as k
from shapely import union_all,LineString,Point
D,B=map(Path,sys.argv[1:3]);ls=['gtl','g1','g2','g3','g4','gbl'];sheets={l:layer(D,l) for l in ls};drills=union_all([shape(p)for file in D.glob('*.drl') for o in ExcellonFile.open(file).objects for p in o.to_primitives(MM)]);rs={l:sheets[l][0]['GND'].difference(drills)for l in ('g1','g4')};ref=[]
for l,plane in [('gtl','g1'),('g2','g1'),('g3','g4'),('gbl','g4')]:
 for name,st in sorted(sheets[l][2].items()):
  paths=union_all([q for q,w in st]);lost=paths.difference(rs[plane]);leng=paths.length;ref.append(dict(layer=l,nominal_reference=plane,net=name,mm=round(leng,5),missing_mm=round(lost.length,5),percent=round(100*(1-lost.length/leng),4)))
rt={};b=k.LoadBoard(str(B));assert b.GetCopperLayerCount()==6
vs={t.m_Uuid.AsString():t for t in b.GetTracks() if isinstance(t,k.PCB_VIA)};g=[v for v in vs.values() if v.GetNetname()=='GND'];c=b.GetConnectivity();GG=[v for v in g if all(c.IsConnectedOnLayer(v,l) for l in [k.In1_Cu,k.In4_Cu])];xy=lambda p:tuple(v/1e6 for v in p)
for v in vs.values():
 n=v.GetNetname();
 if n.startswith(('USB','CRX','CTX','PCIE','HDMI0')) and n.endswith(('_N','_P')):
  p=xy(v.GetPosition());d,i=min((math.dist(p,xy(s.GetPosition())),s.m_Uuid.AsString()) for s in GG);rt.setdefault(n,[]).append({'via':v.m_Uuid.AsString(),'xy':p,'nearest_connected_in1_in4_GND_via':i,'mm':round(d,4)})
# These local strips cut known rigid bays and compare F/In/B independently. Count
# intersecting copper nets and their actual occupied line length, not zone counts.
xcuts={'west_service':[(103,-142),(103,-178)],'east_power_dock':[(171,-101),(171,-142)],'south_XT_fuse':[(148,-179),(185,-179)]};cuts={}
for tag,ends in xcuts.items():
 line=LineString(ends);cuts[tag]={}
 for l in ls:
  hits={n:round(line.intersection(geo).length,4) for n,geo in sheets[l][0].items() if line.intersects(geo)};cuts[tag][l]=dict(nets=hits,foreign_to_ground_count=len(set(hits)-{'GND','?'}))
print(json.dumps(dict(board_sha256=hashlib.sha256(B.read_bytes()).hexdigest(),copper_sha256={l:hashlib.sha256(next(D.glob('*.'+l)).read_bytes()).hexdigest() for l in ls},reference_legs=ref,transitions=rt,local_crossings=cuts,notes='Foil centreline projection onto adjacent exposed GND net, minus both Excellon hit lists. Missing regions include launches; single proxy for continuity only. Interior g2/g3 use nearest nominal GND foil. Return-via nearest distance in plane, not loop inductance.'),indent=2))

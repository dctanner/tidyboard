"""Register real acoustic NPTH and six X2 foils incl exact masked/pasted center by signed primitive geometry."""
import sys,hashlib,json,math
from pathlib import Path
from geometry import *
sys.path.insert(0,'manufacturing/argo-process');from plot_check import read_x2,geom,lookup,ExcellonFile
C=Path(sys.argv[1]);F=C/'films';board=C/'src/hardware/audio-select/tidyboard.kicad_pcb';b=k.LoadBoard(str(board));mic=b.FindFootprintByReference('U1001');p=next(p for p in mic.Pads() if not p.GetNumber() and p.GetDrillSize().x);x,y=xy(p.GetPosition());ctr=s.Point(x,-y);dia=p.GetDrillSize().x/1e6;base=ctr.buffer(dia/2,quad_segs=96);foil={};assert mic.IsFlipped() and dia==.5;holes={}
for t in ['PTH','NPTH']:
 raw=[geom(o) for o in ExcellonFile.open(lookup(F,'*-'+t+'.drl')).objects];hit=[g for g in raw if g.intersects(base)];holes[t]=[list(q.bounds) for q in hit];assert len(hit)==(t=='NPTH');
 if hit:assert hit[0].centroid.distance(ctr)<.001 and abs(hit[0].bounds[2]-hit[0].bounds[0]-dia)<.002
for ext in ['gtl','g1','g2','g3','g4','gbl','gtp','gbp']:
 hit=[]
 for o,tags in read_x2(lookup(F,'*.'+ext)):
  g=geom(o)
  if g.distance(ctr)<1.65:hit.append(g)
 g=s.union_all(hit);foil[ext]={'metal_or_paste_in_bore_mm2':round(g.intersection(base).area,8),'nearest_edge_mm':None if g.is_empty else round(g.distance(ctr),5)};assert g.intersection(base).area<1e-7,(ext,foil[ext])
for ext in ['gts','gbs']:
 mask=s.union_all([g for o,tags in read_x2(lookup(F,'*.'+ext)) if (g:=geom(o)).distance(ctr)<1.65]);foil[ext]={'r0p24_open_area_fraction':mask.intersection(ctr.buffer(.24)).area/ctr.buffer(.24).area};assert foil[ext]['r0p24_open_area_fraction']>.999
j=dict(board_sha256=hashlib.sha256(board.read_bytes()).hexdigest(),part='U1001',mounted='B',exit='F',native_xy_mm=[x,y],nonplated_diameter_mm=dia,registered_hits=holes,foil=foil,passed=True,limit='Physical case/gasket seal, assembly cleanliness, membrane, port length and acoustic response not tested.');(C/'mic-film.json').write_text(json.dumps(j,indent=2)+'\n')

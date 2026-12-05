"""Produce shop tables ONLY after exact native plots have passed process_cam & cam_audit.
Usage: keyed_inspect.py audit-work-dir output-dir. Drill coords mm plotted datum (Y up).
"""
import csv,json,sys,hashlib,math
from pathlib import Path
import pcbnew as k
ROOT=Path(__file__).resolve().parents[2];BOARD=ROOT/'hardware/tidyboard/tidyboard.kicad_pcb';sys.path.insert(0,str(ROOT/'hardware/tidyboard/tools'))
from keyed_legends import LABELS
LABELS=dict(LABELS,J530='J530\nHOST HS')
from sexpr import load
from shapely import union_all
sys.path.insert(0,str(BOARD.parents[2]/'manufacturing/argo-process'))
from plot_check import read_x2,geom,lookup
from gerbonara import ExcellonFile
w,out=map(Path,sys.argv[1:3]);out.mkdir(exist_ok=True,parents=True);assert (w/'check/native.sha256').read_text().strip()==hashlib.sha256(BOARD.read_bytes()).hexdigest();cam=w/'films';b=k.LoadBoard(str(BOARD));holes=json.loads((w/'holes.json').read_text());features=json.loads((w/'check/features.json').read_text());assert not features['issues'];ident=lambda x,y:(round(x,6),round(y,6));byxy={ident(r['x'],r['y']):r for r in holes};assert len(byxy)==len(holes)==features['registered_drills'];hits={}
def table(name,rows):
 with (out/name).open('w',newline='') as f:
  wr=csv.DictWriter(f,rows[0].keys(),lineterminator='\n');wr.writeheader();wr.writerows(rows)
for row in features['plated_in_land']:
 key=ident(*row['xy']);assert byxy[key]['kind']==row['kind'] and byxy[key]['id']==row['drill'];hits.setdefault(key,{}).setdefault(row['layer'],set()).add(row['land'])
# Record tool CENTERLINE ends even for rotated slots. Diameter and overall length are finished values.
ends={}
for cls in ('PTH','NPTH'):
 for o in ExcellonFile.open(lookup(cam,'*-'+cls+'.drl')).objects:
  x1,y1,x2,y2=(o.x1,o.y1,o.x2,o.y2) if hasattr(o,'x2') else (o.x,o.y,o.x,o.y);center=((x1+x2)/2,(y1+y2)/2);key,=[k for k in byxy if math.dist(k,center)<.001];assert key not in ends;ends[key]=(x1,y1,x2,y2)
assert set(ends)==set(byxy)
vs={v.m_Uuid.AsString():v for v in b.GetTracks() if isinstance(v,k.PCB_VIA)}
for r in holes:
 key=ident(r['x'],r['y']);side=hits.get(key,{});r.update(top_land=';'.join(sorted(side.get('gtl',[]))),bottom_land=';'.join(sorted(side.get('gbl',[]))),shop_class=('resin fill + planar Cu cap BOTH faces' if side else 'NO plating / NO fill' if r['kind']=='NPTH' else 'OPEN solderable component hole' if r['kind']=='PTH' else 'ordinary tented via; no paste'));r['x_mm']=r.pop('x');r['y_mm_y_up']=r.pop('y');r.update(zip(('tool_x1','tool_y1','tool_x2','tool_y2'),ends[key]))
 if r['kind']=='via':
  v=vs[r['id']];assert (v.GetFillingMode()==k.FILLING_MODE_FILLED)==(v.GetCappingMode()==k.CAPPING_MODE_CAPPED)==bool(side),('cap process mismatches registered CAM',r)
assert sum(r['id']=='J610.' and r['width']==r['length']==.65 and r['kind']=='NPTH' for r in holes)==2
assert sum(r['id'].startswith('J201.') and ((r['width'],r['length'])in [(2.95,2.95),(.85,1.95)]) for r in holes)==4
fp=b.FindFootprintByReference('J610');assert not any(g.GetLayer()==k.Edge_Cuts for g in fp.GraphicalItems());assert not any(p.GetAttribute()!=k.PAD_ATTRIB_NPTH for p in fp.Pads() if not p.GetNumber());table('drill-traveler.csv',holes)
# Printed legends and mating-side pin identities independently against physical pad net names.
checks={'J102':['+5V','FAN_PWM','GND','TACHO'],'J103':['GND','+3V3','GPIO2','GPIO3'],'J401':['/battery/ADAPTER','GND'],'J202':['/battery/TAP'+str(i)for i in range(4)],'J203':['/battery/TS_CHG','GND','/battery/TS_BMS','/battery/RAW_NEG'],'J800':['GND','SERVO_12V_SW','/servo/SERVO_DATA']};silks={side:{t.GetText() for t in b.GetDrawings() if isinstance(t,k.PCB_TEXT) and t.GetLayer()==side} for side in (k.F_SilkS,k.B_SilkS)};rows=[]
for r in LABELS:
 f=b.FindFootprintByReference(r);silk=silks[k.B_SilkS if r in ('J202','J203') else k.F_SilkS];assert LABELS[r] in silk,(r,LABELS[r]);
 for p in f.Pads():
  n=p.GetNumber();net=p.GetNetname();pos=p.GetPosition();
  if n.isdigit() and r in checks and 1<=int(n)<=len(checks[r]):assert net==checks[r][int(n)-1] and r+':1' in silk,(r,n,net)
  # Side denotes the fitted component face. XY is the same top-view board datum on both faces.
  attr=p.GetAttribute()
  if n: land=n
  elif attr==k.PAD_ATTRIB_NPTH: land='(unplated locator hole)'
  elif attr==k.PAD_ATTRIB_SMD and (p.IsOnLayer(k.F_Paste) or p.IsOnLayer(k.B_Paste)): land='(unnumbered SMT solder land)'
  else: raise ValueError(f'Unclassified unnamed pad on {r}: {attr}')
  rows.append(dict(ref=r,device=f.GetValue(),side='bottom' if f.IsFlipped() else 'top',pad=land,net=net,x_mm=pos.x/1e6,y_mm_y_down=pos.y/1e6))
assert {v['side'] for v in rows if v['ref']=='SW900'}=={'top'} and sorted(v['pad'] for v in rows if v['ref']=='SW900')==['1','1','2','2']
assert sum(v['ref']=='J611' and v['pad']=='(unnumbered SMT solder land)' for v in rows)==2
table('assembly-pin-map.csv',rows)
# Area ratio = open area/(wall perimeter x foil thickness). Actual paste, not Cu pad dimensions.
# Merge intersecting exposures per opening (rects + regions). Report all candidates below 0.66;
# do not "fix" by deleting paste. 80um laser-cut foil is a starting proposal, not a release.
screen=[]
for side,ext in [('top','gtp'),('bottom','gbp')]:
 objs=[geom(o) for o,a in read_x2(lookup(cam,'*.'+ext))];polys=list(union_all(objs).geoms)
 for p in sorted(polys,key=lambda p:(p.centroid.x,p.centroid.y)):
  ratio=p.area/(p.length*.080);screen.append(dict(side=side,x_mm=round(p.centroid.x,5),y_mm_y_up=round(p.centroid.y,5),aperture_mm2=round(p.area,6),wall_length_mm=round(p.length,5),ratio_80um=round(ratio,4),action='HOLD aperture/process review' if ratio<.66 else 'screen only / SPI required'))
table('stencil-screen.csv',screen)
print(json.dumps(dict(board_sha256=hashlib.sha256(BOARD.read_bytes()).hexdigest(),registered_holes=len(holes),plated=sum(r['kind']!='NPTH' for r in holes),nonplated=sum(r['kind']=='NPTH' for r in holes),plot_overlap_records=len(features['plated_in_land']),distinct_fill_cap_holes=len(hits),area_ratio_flags=sum('HOLD' in r['action'] for r in screen),paste_openings=len(screen),pin_map_rows=len(rows)),indent=2))

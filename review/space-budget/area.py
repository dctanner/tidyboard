#!/usr/bin/env python3
"""TidyBoard placement budget. Reads native courtyards + registered fitted model bounds, not pour areas."""
import argparse, csv, hashlib, json, re, sys
from collections import defaultdict
from pathlib import Path
import pcbnew as k
from shapely import Polygon, box, union_all

ROOT=Path(__file__).resolve().parents[2]
BASE='hardware/size25-six/tidyboard.kicad_pcb'
SHA=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
# Order is stable (also used by figure callouts), not a ranking of importance.
SECTIONS={
 'A':('CM5 and module sockets','#7952a6'), 'B':('3S charger and adapter input','#d87623'),
 'C':('Pack entry, cell BMS and taps','#b14f38'), 'D':('Run/charge transfer and reverse block','#975f2f'),
 'E':('5 V converter and branch fuse','#4b83c5'), 'F':('12 V servo buck-boost','#278e83'),
 'G':('Servo cutoff, energy absorption and data','#33875c'), 'H':('ARM, undervoltage and shutdown','#ac4777'),
 'I':('Two powered USB hosts and controls','#126e99'), 'J':('USB flashing/service port','#468da0'),
 'K':('Expansion, video, sensors and local I/O','#69763e')}

def section(ref,s):
 if ref in {'MODULE1','CN1','CN2'}:return 'A'
 n=int(re.search(r'\d+',ref)[0]);
 if s=='/battery/':return 'B' if n//100==1 or ref=='J401' else ('C' if n//100==2 else 'D')
 if s=='/rail5/':return 'E'
 if s=='/servo12/':return 'F'
 if s=='/servo/':return 'G'
 if s=='/guard/':return 'G' if ref in set('U905 Q903 Q904 D901 D902 C907 C908 C909 C910 C911 R916 R917 R918 R919 R920 R921'.split()) else 'H'
 if s=='/usb-argo/service/':return 'J'
 if s.startswith('/usb-argo/'):return 'I'
 if s in ('/IO/','/CM5 Connector/','/PCIe/'):return 'K'
 raise ValueError((ref,s))

def groups(refs):
 # This is a dependency inventory, not permission to remove a part. Charge transfer shared with RUN
 # is only included when external charging removes the need for transfer altogether (re-engineer path).
 by=lambda s:{r for r,v in refs.items() if v['section']==s}
 pick=lambda s:set(s.split()) & refs.keys()
 return {
  'Charger off-board (incl. dedicated charge/run transfer)':by('B')|pick('K301 R301 D301'),
  'Omit the entire 12 V servo function':by('F')|by('G'),
  'Use external 3S BMS and charger instead of onboard pack management':by('B')|(by('C')-pick('J201 F201'))|pick('K301 R301 D301'),
  'Omit the SuperSpeed host port entirely':{r for r,v in refs.items() if v['sheet']=='/usb-argo/usb31/' or r in 'C601 C602 Q601 Q602 R601 R602 R603 R604 R605'.split()},
  'Omit the second (HS-only) powered host':pick('J530 D530 U530 R530 R531 C530 C531 C532 C533 C603'),
  'Omit microSD; eMMC modules only':pick('J104 U7 C30 R12'),
  'Omit micro-HDMI video':pick('HDMI1 U11 C40 C41'),
  'Omit PCIe flex expansion':pick('J101'),
  'Replace flashing connector with manufacturing fixture':by('J'),
  'Omit 10-pin SPI/GPIO expansion header':pick('J105'),
  'Omit external I²C header only':pick('J103'),
  'Omit fan connector (only with validated alternate cooling)':pick('J102'),
  'Omit both motion sensors and their local passives':pick('U23 U24 R53 C77 C78 C81 C82'),
  'Omit CM5 status LEDs and their local drive':pick('LED1 U14 U16 R29 R34'),
  'Approved: move main fuseholder into harness':pick('F201'),
 }

def outline(b):
 p=k.SHAPE_POLY_SET(); assert b.GetBoardPolygonOutlines(p,False) and p.OutlineCount()==1 and not p.HoleCount(0)
 return chain(p.Outline(0))
def coords(ch):return [(ch.CPoint(i).x/1e6,ch.CPoint(i).y/1e6) for i in range(ch.PointCount())]
def chain(ch):return Polygon(coords(ch))
def shape(p):
 return union_all([Polygon(coords(p.Outline(i)),[coords(p.Hole(i,j)) for j in range(p.HoleCount(i))]) for i in range(p.OutlineCount())]).buffer(0)
def polys(g):
 if g.geom_type=='Polygon':return [g]
 return [p for q in getattr(g,'geoms',[]) for p in polys(q)]
def geomcoords(g):return [[[(round(x,4),round(y,4)) for x,y in ring.coords] for ring in [p.exterior,*p.interiors]] for p in polys(g)]
def csvout(path,rows):
 with path.open('w',newline='') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

def measure(board,bom,xyz,poses,out):
 board,bom,xyz,poses,out=map(Path,(board,bom,xyz,poses,out));out.mkdir(parents=True,exist_ok=True)
 b=k.LoadBoard(str(board)); pcb=outline(b);h=SHA(board); sol=json.loads(xyz.read_bytes()); assert sol['board_sha256']==h,'STEP boxes belong to different copper'
 bodyboxes=sol['occurrence_boxes_xyz_y_up_mm']; roles={r['ref']:r for r in csv.DictReader(bom.open()) if r['population']=='fit'}; pos={r['ref']:r for r in csv.DictReader(poses.open())}; roles['MODULE1']={'sheet':'/CM5 Connector/','value':'Compute Module 5'};assert set(roles)==set(pos)==set(bodyboxes)
 S={};V={};excluded=[]
 for f in b.GetFootprints():
  r=f.GetReference();
  if r not in roles:excluded.append(r);continue
  s=roles[r]['sheet'];side='bottom' if f.IsFlipped() else 'top';assert pos[r]['side']==side and abs(f.GetPosition().x/1e6-float(pos[r]['x_mm']))<.002 and abs(f.GetPosition().y/1e6-float(pos[r]['y_mm']))<.002
  lo,hi=bodyboxes[r];bb=box(lo[0],-hi[1],hi[0],-lo[1]); cr=shape(f.GetCourtyard(k.B_CrtYd if f.IsFlipped() else k.F_CrtYd)); geo=bb.union(cr).intersection(pcb);assert geo.area>0
  S[r]=geo;V[r]=dict(ref=r,section=section(r,s),sheet=s,side=side,value=roles[r]['value'],courtyard_mm2=round(cr.intersection(pcb).area,4),model_box_mm2=round(bb.intersection(pcb).area,4),site_mm2=round(geo.area,4),bounds=[round(t,4) for t in geo.bounds]);
 assert set(S)==set(roles); sides=('top','bottom'); sections={g:{side:union_all([S[r] for r,v in V.items() if v['side']==side and v['section']==g]) for side in sides} for g in SECTIONS};occ={side:union_all([ss[side] for ss in sections.values()]) for side in sides};
 def area(rr):return sum(union_all([S[r] for r in rr if V[r]['side']==side]).area for side in sides)
 allrefs=set(S);total=sum(o.area for o in occ.values()); assert abs(area(allrefs)-total)<1e-6
 rows=[]; fs=[]
 for g,(label,col) in SECTIONS.items():
  rr={r for r,v in V.items() if v['section']==g};top,bot=[sections[g][s].area for s in sides];gross=top+bot
  rows.append(dict(id=g,section=label,refs=len(rr),top_mm2=round(top,2),bottom_mm2=round(bot,2),gross_face_mm2=round(gross,2),pct_of_two_board_faces=round(100*gross/(2*pcb.area),2),exclusive_face_mm2=round(total-area(allrefs-rr),2)))
 for label,rr in groups(V).items():
  gross=area(rr);exc=total-area(allrefs-rr);fs.append(dict(option=label,gross_face_mm2=round(gross,2),outside_other_fitted_envelopes_mm2=round(exc,2),refs=' '.join(sorted(rr))))
 fs.sort(key=lambda v:-v['gross_face_mm2']); rows.sort(key=lambda v:-v['gross_face_mm2']); csvout(out/'sections.csv',rows);csvout(out/'options.csv',fs);csvout(out/'parts.csv',[{k:v for k,v in r.items() if k!='bounds'} for r in sorted(V.values(),key=lambda v:-v['site_mm2'])]);
 posts={f.GetReference():[list(kp/1e6 for kp in (p.GetPosition().x,p.GetPosition().y)) for p in f.Pads() if p.GetAttribute()==k.PAD_ATTRIB_NPTH] for f in b.GetFootprints() if f.GetReference() in ['H1','H2','H3','H4','MODULE1']}
 summary=dict(board_sha256=h,model_sha256=sol['native_assembly_sha256'],bom_sha256=SHA(bom),board_area_mm2=pcb.area,board_bounds=list(pcb.bounds),fitted=len(V),excluded=sorted(excluded),face_occupied_mm2={s:occ[s].area for s in sides},face_percent={s:100*occ[s].area/pcb.area for s in sides},sum_section_overlap_mm2=sum(a.area for v in sections.values() for a in v.values())-total,all_fit_union_mm2=total)
 (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');data=dict(summary=summary,outline=geomcoords(pcb),parts={r:{**v,'rings':geomcoords(S[r])} for r,v in V.items()},posts=posts,legend=SECTIONS,sections=rows)
 (out/'map.json').write_text(json.dumps(data,separators=(',',':'))+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--board',default=ROOT/BASE);ap.add_argument('--bom',default=ROOT/'review/size25-six/bom/bom-per-ref.csv');ap.add_argument('--boxes',default=ROOT/'review/size25-select/proof/solid-fit.json');ap.add_argument('--poses',default=ROOT/'review/size25-select/proof/per-ref.csv');ap.add_argument('--out',default=Path(__file__).resolve().parent/'baseline');a=ap.parse_args();measure(a.board,a.bom,a.boxes,a.poses,a.out)

#!/usr/bin/env python3
"""Regression on the native packed board, unchanged CM5 frame and actual CAM.
Usage: test_pack_seam.py integrated-input.kicad_pcb [packed-checks-directory]
The external fixture and housing remain unqualified. Assumed washer OD=6 mm.
"""
from pathlib import Path
import hashlib,json,math,sys
import pcbnew as k
from shapely.geometry import Polygon,box,Point
from test_joined_loads import run as load_test
D=Path(__file__).resolve().parents[1];pcb=D/'tidyboard.kicad_pcb';C=Path(sys.argv[2]) if len(sys.argv)>2 else D/'checks/seam';src=Path(sys.argv[1]);digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert digest(src)=='e656a7641136cfeb9025fd981d568a6fb7998ae7cdbdfac5dbbdd6bee0d2f675';sha=digest(pcb)
a,b=[k.LoadBoard(str(s)) for s in (src,pcb)];xy=lambda pt:tuple(v/1e6 for v in pt)
def ring(c):return [xy(pt) for pt in c.CPoints()]
def polygon(b):
 q=k.SHAPE_POLY_SET();assert b.GetBoardPolygonOutlines(q,False) and q.OutlineCount()==1;return Polygon(ring(q.Outline(0)))
def protected(b):return {z.m_Uuid.AsString():(tuple(z.GetLayerSet().Seq()),[ring(z.Outline().Outline(i)) for i in range(z.Outline().OutlineCount())]) for z in b.Zones() if z.GetIsRuleArea()}
assert protected(a)==protected(b) and len(protected(b))==3
F=lambda b:{f.GetReference():f for f in b.GetFootprints()};old,new=F(a),F(b);assert old.keys()==new.keys() and len(old)==275
def lands(f):return sorted((p.GetNumber(),tuple(p.GetPosition()),p.GetNetname()) for p in f.Pads())
for r in ['MODULE1','CN1','CN2','HDMI1','J101','J102','J103','J104','J105','J530','J610','J611','J800','U500','U510','U905','SW900']:assert lands(old[r])==lands(new[r]) and old[r].GetOrientationDegrees()==new[r].GetOrientationDegrees()
base,edge=polygon(a),polygon(b);assert edge.bounds==(113.5,68.325,237.,210.25) and abs(edge.area-13511.915)<.001
support={}
for r,expect in {'H1':(211.5,204),'H2':(161,204),'H3':(215.5,128.1),'H4':(161,134)}.items():
 f=new[r];pt=Point(xy(f.GetPosition()));assert xy(f.GetPosition())==expect and list(f.Pads())[0].GetDrillSize().x==3200000
 dist=edge.boundary.distance(pt);assert dist>3.25
 near=[]
 for s,o in new.items():
  if s==r or o.IsDNP():continue
  bb=o.GetBoundingBox(False,False);g=box(*(v/1e6 for v in [bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()]));near.append((g.distance(pt)-3,s))
 margin,closest=min(near);support[r]=dict(xy_mm=expect,FR4_rim_after_3p2_bore_mm=round(dist-1.6,3),rim_after_6mm_washer_mm=round(dist-3,3),washer_to_nearest_footprint_box_mm=round(margin,3),nearest=closest)
 if r in ('H1','H3'):assert margin>.25,(r,closest,margin)
fit=json.loads((C/'fit.json').read_text());assert not fit['objections'] and fit['underside']['stack_nominal_mm']==4 and fit['underside']['cm5_bounds_loaded'];assert not any(fit['vertical_harness_review'][r]['adjacent_bodies_for_z_review'] for r in ('J202','J203'))
for key in ['drc-refill.txt','drc-saved.txt']:
 text=(C/key).read_text();assert all(f'Found 0 {s}' in text for s in ['DRC violations','unconnected pads','Footprint errors'])
assert 'Zero geometric open or short on named nets.' in (C/'cam.txt').read_text() and '1056 numbered pin identities, 322 distinct nets.' in (C/'cam.txt').read_text();process=json.loads((C/'inspection.json').read_text());assert process['board_sha256']==sha and process['registered_holes']==676 and process['area_ratio_flags']==0
loads=load_test(C);assert loads['board_sha256']==sha;power=json.loads((C/'pack-loops.json').read_text());assert power['native_sha256']==sha and power['source_to_sense_single_copper_chain_mohm_80pct_thickness']<38.031 and power['conditional_not_qualified']
# Pessimistically include a whole 1.6-mm spread through one PTH at each end
# of the relocated B-side fuse-to-relay land. No solder/parallel-leg credit.
rho=.01724*(1+.00393*60);through=[]
for ref,padno in [('F201','2'),('K301','11')]:
 pads=[p for p in new[ref].Pads() if p.GetNumber()==padno];bore=min(min(p.GetDrillSize())/1e6 for p in pads);assert bore>0 and all(p.GetAttribute()==k.PAD_ATTRIB_PTH for p in pads)
 r=rho*1.6/(math.pi*(bore+.015)*.015);through.append(dict(ref=ref,pad=padno,minimum_bore_mm=bore,assumed_single_15um_wall_mohm_80C=r))
extra=sum(i['assumed_single_15um_wall_mohm_80C'] for i in through);peak=loads['pack_A_steady_1s_rms'][1];rms=loads['pack_A_steady_1s_rms'][2]
print(json.dumps(dict(board_sha256=sha,baseline_sha256=digest(src),B_fuse_relay_barrel_sensitivity=dict(assumptions=through,extra_peak_mV=extra*peak,extra_rms_W=extra*rms*rms/1000),size_mm=[123.5,141.925],edge_xy=list(edge.exterior.coords),edge_area_mm2=edge.area,panel_rectangle_mm2=edge.envelope.area,panel_reduction_percent=100*(1-edge.envelope.area/base.envelope.area),edge_area_reduction_percent=100*(1-edge.area/base.area),mounting=support,unchanged_rule_areas=len(protected(b)),release='HOLD: engineering review only; no order, fabrication or energization.'),indent=2))

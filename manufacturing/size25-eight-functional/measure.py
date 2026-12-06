"""Fail-open in NO respect: diagnostic scalar ledger for the rejected functional lane. Gate status is always not-qualified; separate native/copper reads from bounded FEM assumptions."""
import sys,hashlib,json,gzip,csv,collections,math,xml.etree.ElementTree as ET
from pathlib import Path
from cells import ROOT,S,k,xy
from fabstack import native,files,sha
sys.path.insert(0,str(ROOT/'manufacturing/assembly'));from audit import erc
sys.path.insert(0,str(ROOT/'review/exact95'));from sections import sample
from shapely import union_all,LineString
from plot_check import read_x2,geom,classify,MM

def measure(B,W):
 j=json.loads((W/'register.json').read_text());f=json.loads((W/'forensics.json').read_text());phys=json.loads((W/'physical.json').read_text());panel=json.loads((W/'panel.json').read_text())[0];assert j['board_sha256']==f['board_sha256']==phys['board_sha256']==sha(B);n=native(B);ext=files(W/'films',8);b=k.LoadBoard(str(B));b.BuildConnectivity();c=b.GetConnectivity();expected={(r['assembled_ref'],r['pad']):r['assembled_pcb_net'] for r in csv.DictReader((ROOT/'hardware/tidyboard/checks/all-pins.csv').open())};nativepins={(p.GetParentFootprint().GetReference(),p.GetNumber()):p.GetNetname() for p in b.GetPads() if p.GetNumber()};xml={(a.get('ref'),a.get('pin')):u.get('name').replace('/','{slash}') if u.get('name').startswith('unconnected-') else u.get('name') for u in ET.parse(W/'pins.xml').findall('.//nets/net') for a in u.findall('node')};assert nativepins==expected==xml and len(expected)==1056;assert erc(json.load(gzip.open(ROOT/'review/exact95/native/erc.json.gz')))==erc(json.loads((W/'erc.json').read_text()));
 ds={};
 for tag in ['saved','refill']:
  d=json.loads((W/(tag+'.json')).read_text());ds[tag]={a:len(d[a]) for a in ['violations','unconnected_items','schematic_parity']};ds[tag]['violation_types']=collections.Counter(v['type'] for v in d['violations']);
 hot={}
 for nn,A,D in [('+5V','U500','U12'),('+5V','U500','U530'),('+5V','U500','CN1'),('GND','U500','CN1'),('GND','U500','J530'),('GND','U500','J611'),('P0_VBUS','U530','J530'),('H1_VBUS','U12','J611'),('+12V_SERVO','C527','U905'),('SERVO_12V_SW','U905','J800'),('+PACK_RUN','Q900','U510'),('+PACK_RUN','Q900','F500'),('BUCK_VIN','F500','U500'),('/battery/RAW_POS','J201','F201'),('/battery/RAW_NEG','J201','R201'),('/battery/FUSED_POS','F201','K301'),('+PACK_PROTECTED','Q301','Q900'),('GND','Q202','U510'),('/battery/CHARGE_BAT','K301','C115')]:
  a=[p for p in b.FindFootprintByReference(A).Pads() if p.GetNetname()==nn];d=[p for p in b.FindFootprintByReference(D).Pads() if p.GetNetname()==nn];assert a and d,(A,D,nn);dr={t.m_Uuid.AsString() for t in d};hot[f'{A}->{D}:{nn}']=all(dr.issubset({t.m_Uuid.AsString() for t in c.GetConnectedItems(p)}) for p in a)
 def mate(br):
  m=br.FindFootprintByReference('MODULE1');orig=xy(m.GetPosition());t=math.radians(m.GetOrientationDegrees());R=lambda p:[round(math.cos(t)*(p[0]-orig[0])-math.sin(t)*(p[1]-orig[1]),6),round(math.sin(t)*(p[0]-orig[0])+math.cos(t)*(p[1]-orig[1]),6)];return {r:[R(xy(br.FindFootprintByReference(r).GetPosition())),R(xy(next(p for p in br.FindFootprintByReference(r).Pads() if p.GetNumber()=='1').GetPosition()))] for r in ['CN1','CN2']}
 mp=mate(b);assert mp==mate(k.LoadBoard(str(S))),'CM5 socket mating change';L={}
 for ee,gr in [('g2','g1'),('g5','g6')]:
  G=union_all([geom(o) for o,a in read_x2(next((W/'films').glob('*.'+gr))) if a.get('.N')==('GND',)]);tot=collections.defaultdict(lambda:[0,0]);
  for o,a in read_x2(next((W/'films').glob('*.'+ee))):
   if classify(o)!='track':continue
   assert type(o).__name__=='Line';ls=LineString([(o.x1,o.y1),(o.x2,o.y2)]);nn=a['.N'][0];tot[nn][0]+=ls.length;tot[nn][1]+=ls.intersection(G).length
  L[ee]=tot
 pan={str(k['panel_mm']):k['achieved'] for k in panel['panels'] if k['method']=='rectangular-grid'};six=[4,12,24];units=list(pan.values());p_cost=[dict(panel=p,units_8L=q,units_6L=u,break_even_8L_to_6L_panel_cost_ratio_at_full_utilization=q/u,lot25_panels_8L=math.ceil(25/q),lot25_panels_6L=math.ceil(25/u)) for (p,q),u in zip(pan.items(),six)];dens=n['copper_mm'];th=n['mm_center_depths_from_L1'][-1];viaA=math.pi*.30*.025;r20=1.724e-5*th/viaA;con=400*viaA*1e-6/(th*1e-3);return dict(status='REJECT — incomplete and electrically open; do not build',board_sha256=sha(B),source_sha256=sha(S),stack=n,area=j['outline'],native=ds,erc_legacy_warnings_same_identity=41,xml_native_source_pin_ids=len(nativepins),parts=len(list(b.GetFootprints())),CM5_exact_socket_and_pin1_centers_in_module_frame=mp,cam=dict(films=ext,drills=j['drills'],pins=f['named_pin_identities_seen'],nets=f['named_nets_seen'],pin_islands=f['geometric_pin_islands'],pure_pin_islands=f['pure_pin_islands'],split_nets=len(f['split_named_nets']),shorts=f['shorted_islands'],split_flashes=f['ambiguous_or_drill_split_X2_flashes'],orphan_or_nonpure_routed_label_entries=len(f['orphan_or_nonpure_routed_labels'])),native_positive_and_return_pin_witnesses=hot,new_corridor_mm_length_and_adjacent_ground_projection=L,actual_outer_section_samples=sample(W/'films'),actual_panel_screen=p_cost,thermal_barrel_first_order=dict(finished_bore_mm=.30,pad_mm=.65,assumed_wall_mm=.025,R20_milliohm_per_barrel=r20*1000,barrel_vertical_conductance_W_per_K=con,ideal_six_parallel_R20_milliohm=r20*1000/6,wall_um_sensitivities={str(t):dict(ideal_six_parallel_R20_milliohm=r20*1000/6*25/t,six_K_W_per_K=6*con*t/25) for t in (18,20,25)},limitations='No guarantee of wall thickness, thermal spreading, equal sharing, temperature or rating. POFV still requires vendor cap/fill.'),release=False)
if __name__=='__main__':print(json.dumps(measure(*map(Path,sys.argv[1:3])),indent=1))

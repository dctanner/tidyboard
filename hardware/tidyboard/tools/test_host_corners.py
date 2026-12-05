"""Check all 2x2 orientations and the loaded plug pair, not the switch output.
Inputs produced by host_copper.py and host_fem.py. --release also enforces the
unmet system corners; regression success is NOT a successful release test.
"""
import argparse,csv,gzip,hashlib,itertools,json,math
from pathlib import Path
D=Path(__file__).resolve().parents[1]

def run(board,model,baseline):
 d=json.loads(model.read_text());sha=hashlib.sha256(board.read_bytes()).hexdigest();assert d['board_sha256']==sha
 assert d['max_element_area_mm2']<=.075 and all(r['area_nodes']>200000 for r in d['rows'])
 rows=list(csv.DictReader((D.parents[1]/'manufacturing/final/data/lands.csv').open())); net={(r['ref'],r['pad']):r['net'] for r in rows}
 bom={r['ref']:r for r in csv.DictReader((D.parents[1]/'manufacturing/final/data/bom-per-ref.csv').open())}
 assert [bom[r]['candidate_mpn'] for r in ('U12','R51','C53','U22','U530')]==['TPS22950CDDCR','ERA-2AEB6040X','10TPB220ML','HD3SS3220RNHR','TPS25810RVCR']
 for r,s in {'U12':{'1':'SS_VBUS_GATE','2':'+5V','3':'GND','4':'Net-(U12-ILIM)','5':'H1_VBUS','6':'unconnected-(U12-FLT-Pad6)'},'C53':{'1':'H1_VBUS','2':'GND'},'R51':{'1':'Net-(U12-ILIM)','2':'GND'},'U530':{'7':'+5V','8':'GND','4':'+5V'},'U22':{'3':'SS_MODE','27':'SS_ATT_N','30':'+5V'},'R601':{'1':'+5V','2':'SS_MODE'},'R604':{'1':'VBUS_EN','2':'SS_VBUS_GATE'}}.items():
  assert all(net[r,i]==n for i,n in s.items())
 assert bom['R601']['value']=='499k 1%' and {r for (r,i),n in net.items() if n=='SERVICE_VBUS_ISO'}=={'J610'}
 def hot(m):return [r for r in m['rows'] if abs(r['U500_V']-4.96)<1e-8]
 a=hot(d);assert {tuple(r['orient']) for r in a}==set(itertools.product(range(2),repeat=2))
 for r in a:
  assert r['each_USB_contact_mohm']==50 and r['Cu_C']==80 and r['Cu_thickness_fraction']==.9
  for j in ('J530','J611'):
   assert 4.75<=r[j+'_V']<4.96 and r[j+'_return_including_contacts_mV']>20
  # Reinsert the removed part's 135mOhm hot path in the same circuit; same load and Rp.
  assert r['J611_V']-(.135-.068)*1.5007<4.75
 coarse=json.loads(baseline.read_text());assert coarse['board_sha256']==sha and coarse['max_element_area_mm2']>d['max_element_area_mm2']
 keys=['J530_V','J611_V','VCONN0_V','VCONN1_V','CM5_V'];diff=max(abs(r[k]-q[k]) for r,q in zip(a,hot(coarse),strict=True) for k in keys);assert diff<.004,(diff,'refine the mesh')
 low={k:min(r[k] for r in a) for k in keys};floor={k:4.96+4.75-v for k,v in low.items()}
 # Datasheet tables and bounded component tolerances, not certified inrush limits.
 c_min=220e-6*.8*.8;cmax=220e-6*1.2*1.4 + 10e-6*1.1*1.15 + 10e-6 # humidity upper screen, C52 and attached reference load
 rlo=604*(1-.001)*(1-25e-6*100);rhi=604*(1+.001)*(1+25e-6*100)
 assert rhi<610 and 1.54>1.501
 oc_max_est=2.46*(610/rlo)**1.072
 fixture=.8*5.25*cmax/.0006;avg_step=1.5+.25+1.5+.2
 # Illustrative first 40us: hold-up capacitance ALONE at 40mV; not how much ceramic to add.
 dynamic={'C53_min_endurance_F':c_min,'J611_Cmax_with_10u_fixture_F':cmax,'VC53_over_rating':5.25/10,'C53_surge_test_V_not_operating_rating':11.5,'Q_to_5p25_C':cmax*5.25,'stored_J':.5*cmax*5.25**2,'powered_discharge_to_0p8_s':185*cmax*math.log(5.25/.8),'10to90_inrush_A_if_typical_slew':fixture,'ILIM_R_hot_cold_ohm':[rlo,rhi],'OC_max_A_fit_not_guarantee':oc_max_est,'coincident_fault_A_example':5.05+oc_max_est+1.82+.410+.375,'both_host_step_A':avg_step,'C_only_F_for_40us_40mV':avg_step*40e-6/.040,'CM5_if_300mV_negative_step_V':low['CM5_V']+.10827-.30,'CM5_if_high_line_no_load_300mV_positive_step_V':5.19+.30}
 assert dynamic['coincident_fault_A_example']>10 and dynamic['powered_discharge_to_0p8_s']<.65
 holds=[]
 for k,v in low.items():
  if v<4.75:holds.append(f'{k} {v:.4f} V at 4.960 V U500 trough <4.75 V')
 if dynamic['CM5_if_300mV_negative_step_V']<4.75 or dynamic['CM5_if_high_line_no_load_300mV_positive_step_V']>5.25:holds.append('OKR step envelope cannot establish CM5 voltage limits; 300mV is a datasheet example, not a worst-case bound.')
 holds+=['CN1 current rating/grouped mating unresolved; 5 A load is a simulator condition only.','No guaranteed hot C-suffix power-off leakage, hard maximum fault peak, as-installed R/ESR or converter transient qualification.']
 return dict(board_sha256=sha,simultaneous_VBUS_A=[1.5,1.5],VCONN_A=[.25,.20],other_A=5.05,mesh_pair_max_delta_V=diff,lowest_at_U500_4p96=low,required_U500_trough_V=floor,transients=dynamic,release_holds=holds)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('model',type=Path);ap.add_argument('coarse',type=Path);ap.add_argument('--board',type=Path,default=D/'tidyboard.kicad_pcb');ap.add_argument('--release',action='store_true');a=ap.parse_args();result=run(a.board,a.model,a.coarse);print(json.dumps(result,indent=2));raise SystemExit(1 if a.release and result['release_holds'] else 0)

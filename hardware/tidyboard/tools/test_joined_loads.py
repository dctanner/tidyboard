"""Acceptance for the two joined simultaneous-load models. Regression != hardware qualification.
--release also checks the unmet VCONN, regulation and contact release criteria.
"""
from pathlib import Path
import hashlib,json,sys,itertools
D=Path(__file__).resolve().parents[1];C=D/'checks/eco';pins=['J530_V','J611_V','VCONN0_V','VCONN1_V','CM5_V']
def run(model_dir=None):
 # Packed boards retain the inherited results as provenance. Require the
 # exact packed model hashes below rather than reusing an integrated result.
 model_dir=Path(model_dir) if model_dir is not None else (D/'checks/seam' if (D/'checks/seam').is_dir() else C)
 sha=hashlib.sha256((D/'tidyboard.kicad_pcb').read_bytes()).hexdigest();result={}
 for k in ('stress','distributed'):
  ds=[json.loads((model_dir/(k+a+'.json')).read_text()) for a in ('.075','.30')];assert all(d['board_sha256']==sha and len(d['rows'])==24 for d in ds);assert all(d['load_case']==('distributed' if k=='distributed' else '5A-CM5-stress-not-rating') for d in ds)
  def hot(d):return {tuple(r['orient']):r for r in d['rows'] if r['U500_V']==4.96 and r['Cu_C']==80 and r['Cu_thickness_fraction']==.9 and r['each_USB_contact_mohm']==50}
  a,b=map(hot,ds);assert set(a)==set(b)==set(itertools.product((0,1),repeat=2));delta=max(abs(a[o][p]-b[o][p]) for o in a for p in pins);assert delta<.003
  v={p:min(r[p] for r in a.values()) for p in pins};assert min(v[p] for p in pins[:2])>=4.75;assert max(v[p] for p in pins[2:4])<4.75
  result[k]={'minimum_V_at_4p96':v,'required_minimum_U500_V':{p:4.96+4.75-volts for p,volts in v.items()},'mesh_pair_max_delta_V':delta}
 c=json.loads((D.parents[1]/'manufacturing/final/data/power-corners.json').read_text())['converter'];assert c['CM5_feed_A']==2.95 and c['pack_steady_A']<9 and c['pack_repeating_rms_A']<9 and c['pack_1s_A']<11 and c['legacy_rejected_at_9V_5p19V_A']>9
 before=json.loads((C/'before-distributed.json').read_text());assert before['board_sha256']!=sha and min(r['J530_V'] for r in before['rows'] if r['U500_V']==4.96)<4.75
 return {'board_sha256':sha,'simultaneous_A':{'VBUS':[1.5,1.5],'VCONN':[.25,.20],'5V_total':8.5},'cases':result,'pack_A_steady_1s_rms':[c['pack_steady_A'],c['pack_1s_A'],c['pack_repeating_rms_A']],'release_holds':['Loaded VCONN <4.75 V at 4.96 V delivered; trim and converter dynamics do not ensure window.','No manufacturer grouped current approval, hot contact data, dynamic electrical, thermal or mechanical qualification.']}
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--release',action='store_true');p.add_argument('--checks',type=Path);args=p.parse_args()
 r=run(args.checks);print(json.dumps(r,indent=2));raise SystemExit(1 if args.release and r['release_holds'] else 0)

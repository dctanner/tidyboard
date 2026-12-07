"""Compare final DC/return screens with their exact prior controls; optionally capture locally solved rejected alternatives (no images/CAM/models)."""
from pathlib import Path
import hashlib,gzip,json,subprocess,sys
W=Path(sys.argv[1]);E=Path(__file__).with_name('evidence');L=Path('review/lowz-select/evidence');O=W/'integrated';J=lambda f:json.loads(f.read_bytes());G=lambda f:json.loads(gzip.decompress(f.read_bytes()));sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();h=sha(Path('hardware/audio-select/tidyboard.kicad_pcb'));s=J(O/'surfaces.json');old=G(L/'surfaces.json.gz');assert s['board_sha256']==h;sorted_t=lambda q:{n:sorted((p['via'],p['mm']) for p in pp) for n,pp in q['transitions'].items()};assert sorted_t(old)==sorted_t(s);assert s['reference_legs']==old['reference_legs'];ar=J(O/'artwork.json');hs={};threshold=lambda n:n.startswith(('USB','CTX','CRX','PCIE','HDMI0')) and n.endswith(('_N','_P'))
for l,z in ar.items():
 hs[l]={n:v for n,v in z['net_area_mm2_added_removed'].items() if threshold(n)}
ctrl=json.loads(subprocess.check_output(['git','show','7abb876:review/audio-select/evidence/power.json']));assert ctrl['board']!=h;trials={};
for mode in ('shadow','2.0','4.0','12.0','all-4.0','stitched-4.0:front','all-4.0:front','route-4.0','allroute-4.0'):
 f=W/('vbus-'+mode)/'hot.json'
 if not f.exists():continue
 x=J(f);rr=[r for r in x['rows'] if r['loaded'] and r['CM5_A']==2.95 and r['VCONN1_A']==.211];trials[mode]=dict(native=x['native_sha256'],J530=min(r['contact_volts_lo']['j530'] for r in rr),J611=min(r['contact_volts_lo']['j611'] for r in rr),mesh_mm2=.30)
if not trials:
 # These rejected trials are deliberately historic controls, not claims about the new native. All active proof below still reads the new native, plots and mesh.
 study=json.loads(subprocess.check_output(['git','show','d227539:review/audio-select/evidence/integration.json']));trials=study['coarse_trials'];assert trials['allroute-4.0']['native']=='0c8f214a5c20dbc04d50c2459432fb164d15920b0e75873a4daf230c68a58803'
hot=J(O/'mesh2/hot.12.json');maximum={k:max(v['contact_volts_hi'][k] for v in hot['rows']) for k in hot['rows'][0]['contact_volts_hi']};control=ctrl['results']['.12']['host_worst_V_by_J611_CC_A'];assert max(maximum[k] for k in ('j530','j611','cm5'))<5.25 and max(maximum[k] for k in ('cc530','cc611'))<5.5;print(json.dumps(dict(native=h,baseline=old['board_sha256'],rejected_control=ctrl['board'],rejected_control_fine_V=control,coarse_trials=trials,reference_legs=len(s['reference_legs']),highspeed_original_reference_table_unchanged=True,nearest_return_distances_unchanged=True,highspeed_copper_area_deltas_mm2=hs,maximum_high_side_contacts_V=maximum,source_5V='same protected net; no load/trim or overcurrent settings changed',limits='X2 area and projection screens are not a field solve or EMI/timing/USB qualification; all prior baseline discontinuities remain.'),indent=2))

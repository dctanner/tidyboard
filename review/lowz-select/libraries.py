"""Audit all ECO library pad signatures and resolved plated via process flags vs post-drill CAM; emit engineering-only drill schedule (no machine instructions)."""
import sys,json,csv,hashlib,collections
from pathlib import Path
import pcbnew as k
W=Path(sys.argv[1]);H=Path('hardware/lowz-select');src=H/'tidyboard.kicad_pcb';sys.path.insert(0,'manufacturing/size25');from overlay import pad_signature
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();b=k.LoadBoard(str(src));bf=k.LoadBoard('hardware/compact-bias/tidyboard.kicad_pcb');F={f.GetReference():f for f in b.GetFootprints()};jj=json.load((W/'fit2/items.json').open());assert h(src)==jj['board_sha256'];libs={}
for r in sorted(set(jj['changed'])|{'C911'}):
 f=F[r];lib,name=f.GetFPIDAsString().split(':');folder=H/(lib+'.pretty');folder=folder if folder.is_dir() else Path('/usr/share/kicad/footprints')/(lib+'.pretty');l=k.FootprintLoad(str(folder),name);assert l and pad_signature(l)==pad_signature(f),r;libs[r]=dict(library=f.GetFPIDAsString(),file_sha256=h(folder/(name+'.kicad_mod')),pad_signature=pad_signature(l),model_filename=[m.m_Filename for m in l.Models()],native_nets={p.GetNumber():p.GetNetname()for p in f.Pads()if p.GetNumber()})
via=lambda br:{v.m_Uuid.AsString():v for v in br.GetTracks() if isinstance(v,k.PCB_VIA)};old,new=via(bf),via(b);features=json.load((W/'cam2/features.json').open())['plated_in_land'];lands=collections.defaultdict(set)
for v in features:
 if v['kind']=='via':lands[v['drill']].add(v['layer']+':'+v['land'])
rows=[]
for i,v in sorted(new.items()):
 x,y=v.GetPosition();fill=v.GetFillingMode()==k.FILLING_MODE_FILLED;cap=v.GetCappingMode()==k.CAPPING_MODE_CAPPED;assert fill==cap==bool(lands.get(i));rows.append(dict(uuid=i,net=v.GetNetname(),x_native_mm=x/1e6,y_native_mm=y/1e6,front_land_dia_mm=v.GetWidth(k.F_Cu)/1e6,back_land_dia_mm=v.GetWidth(k.B_Cu)/1e6,drill_mm=v.GetDrillValue()/1e6,front_tented=bool(v.IsTented(k.F_Cu)),back_tented=bool(v.IsTented(k.B_Cu)),filled=fill,copper_capped=cap,in_land=';'.join(sorted(lands.get(i,()))),identity=('parent' if old[i].GetPosition()==v.GetPosition() else 'relocated parent') if i in old else 'added'))
assert len(set(old)-set(new))==3 and len(new)==860 and len(lands)==309;assert sum(r['filled']for r in rows)==309;assert sum(r['identity']=='added'for r in rows)==127;assert sum(r['identity']=='relocated parent'for r in rows)==4
with (W/'via-review.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
(W/'libraries.json').write_text(json.dumps(dict(board_sha256=h(src),installed_land_libraries=libs,via_review_sha256=h(W/'via-review.csv'),numbered_land_matching='canonicalized pad number, own-face admitted signed local XY, pad size and drill; independent X2 GDS stencil separately tested'),indent=2)+'\n')

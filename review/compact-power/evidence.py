"""Collect reproducible scalar outputs only from isolated pre-run outputs. No reference boards overwritten."""
from pathlib import Path
import collections,json,csv,shutil,sys,hashlib,math
D=Path(__file__).resolve().parent;R=D.parents[1];out=D/'data';out.mkdir(exist_ok=True);W=Path(sys.argv[1]);S=W/'cam6';F=W/'fit6';B=Path('/var/tmp/tb-harness-reloc');src=R/'hardware/compact-power/tidyboard.kicad_pcb';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();native=sha(src);assert native=='a030a796d22d725a753e8d736835364ce33e733934027571928822a8cbc4aacd';read=lambda f:json.loads(f.read_text());write=lambda n,q:(out/n).write_text(json.dumps(q,indent=1)+'\n');old=B/'final-cam';a,b=map(read,[old/'register.json',S/'register.json']);assert native==b['board_sha256'];fit=read(F/'solid.json');assert fit['native_sha256']==native and len(fit['boxes'])==263 and not fit['positive_changed_common_mm3'];assert read(S/'paths.json')==read(old/'paths.json');k='adjacent_plane_projection_mm_total_GND_5V';proj=max(abs(i-j)for key,xx in a[k].items()for i,j in zip(xx,b[k][key]));assert proj<.0001;pc='pair_width_gap_screen';diff=[]
for key,v in b[pc].items():
 for field,val in v.items():
  if a[pc][key][field]!=val:
   assert field.startswith('side_ground');diff.append([key,field,round(a[pc][key][field],6),round(val,6)])
assert a['through_transitions_nearest_ground_via_center_mm']==b['through_transitions_nearest_ground_via_center_mm'];write('si-delta.json',dict(board_sha256=native,mate_lengths_and_gap_histograms_identical=True,all_registered_paths_identical=True,nearest_ground_at_transitions_identical=len(b['through_transitions_nearest_ground_via_center_mm']),max_adjacent_reference_delta_mm=proj,side_copper_changes_mm=diff));
for n in 'saved refill erc partitions register paths fit panel'.split():shutil.copyfile(S/(n+'.json'),out/(n+'.json'))
shutil.copyfile(S/'film.log',out/'film.txt');shutil.copyfile(F/'assembly.json',out/'assembly.json');shutil.copyfile(F/'solid.json',out/'solid.json');
for n in ('summary.json','bom-per-ref.csv','grouped-materials.csv','placement-review.csv'):shutil.copyfile(F/'bom'/n,out/('bom-'+n if n=='summary.json'else n))
for i,j in [('baseall','incumbent'),('ecor','sense-only'),('all6','implemented')]:
 for step in ('.15','.075'):shutil.copyfile(W/(i+step+'.json'),out/(j+'-ports'+step+'.json'))
for s in ('.30','.15'):
 for name,p in [('incumbent',B/'power'/('joined_power-'+s+'.json')),('implemented',W/('feed6'+s+'.json'))]:shutil.copyfile(p,out/(name+'-feed'+s+'.json'))
summary={}
for i in ['incumbent','sense-only','implemented']:
 lo=read(out/(i+'-ports.075.json'));hi=read(out/(i+'-ports.15.json'));rows=lo['rows'];r=[v for v in rows if v['CM5_A']==2.95 and v['loaded']];qs={};
 for cc in (.20,.211,.25):
  c=[x for x in r if x['VCONN1_A']==cc];qs[str(cc)]={key:min(x['contact_volts_lo'][key]for x in c)for key in c[0]['contact_volts_lo']}
 summary[i]=dict(board_sha256=lo['native_sha256'],port_voltage_min_by_cc=qs,maximum_contact_voltage_including_idle={key:max(x['contact_volts_hi'][key]for x in rows)for key in rows[0]['contact_volts_hi']},full_copper_loss_min_max=[min(x['copper_W']for x in r),max(x['copper_W']for x in r)],full_switch_contact_loss_range=[min(x['switch_contact_W']for x in r),max(x['switch_contact_W']for x in r)],max_kcl_A=max(x['kcl_A']for x in rows),max_mesh_delta_V=max(abs(x['contact_volts_lo'][z]-y['contact_volts_lo'][z])for x,y in zip(rows,hi['rows'])for z in x['contact_volts_lo']))
write('screen.json',summary)
assets=[]
for p in sorted(W.glob('tps*.pdf')):assets.append(dict(file=p.name,url='https://www.ti.com/lit/ds/symlink/'+p.name,sha256=sha(p)))
for p in sorted(W.glob('TPS*.html')):assets.append(dict(file=p.name,url='https://www.ti.com/product/'+p.stem,sha256=sha(p)))
for p in [F/'native-all.step',F/'top.png',F/'bottom.png']:assets.append(dict(file=str(p),url='private native assembly, do not distribute',sha256=sha(p)))
write('source-manifest.json',assets);print('verified revision, reconstructed SI unchanged except lateral copper:',len(diff),'scalar fields; source manifest:',len(assets))

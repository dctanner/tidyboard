"""Private, no order output. Create view/film manifest only after all hashes/semantic checks."""
import collections,csv,gzip,hashlib,json,shutil,sys
from pathlib import Path
from PIL import Image, ImageDraw
W=Path(sys.argv[1]).resolve();R=Path(__file__).resolve().parents[2];D=R/'hardware/compact-bias';C=W/'cam1';F=W/'fit1';E=W/'evidence';J=lambda p:json.loads(p.read_bytes());H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
s=J(E/'summary.json');sha=H(D/'tidyboard.kicad_pcb');assert sha==s['native_sha256'] and not s['release'];assert H(D/'tidyboard.kicad_dru')==H(R/'hardware/compact-first-bay/tidyboard.kicad_dru') and H(D/'tidyboard.kicad_pro')==H(R/'hardware/compact-first-bay/tidyboard.kicad_pro')
for name in ['saved','refill']:
    p=C/(name+'.json');a=J(p);assert all(not a[key] for key in ('violations','unconnected_items','schematic_parity'));shutil.copyfile(p,E/p.name)

def erc(j):return collections.Counter((r['type'],r['severity'],r['description'],tuple(sorted(i['description']for i in r['items'])))for sh in j['sheets'] for r in sh['violations'])
v=erc(J(C/'erc.json'));assert v==erc(J(R/'review/compact-power/data/erc.json')) and sum(v.values())==41
for p in (W/'land.json',W/'lips.json',F/'bom/placement-review.csv',C/'film.log',C/'process.json'):shutil.copyfile(p,E/p.name)
for p in (C/'erc.json',C/'features.json',F/'assembly.json'):(E/(p.name+'.gz')).write_bytes(gzip.compress(p.read_bytes(),mtime=0))
system=R/'review/harness-fuse/bom/system-materials.csv';parts=list(csv.DictReader(system.open()));assert all(any(r['item'].startswith(ref) and 'mandatory' in r['disposition'] for r in parts) for ref in ('HF1','HH1'));shutil.copyfile(system,E/'system-materials.csv')
land=J(W/'land.json');assert sha==land['board'] and len(land['per_numbered_land_Hausdorff_mm'])==9 and max(land['per_numbered_land_Hausdorff_mm'].values())<.001
lips=J(W/'lips.json');assert sha==lips['native_sha256'] and not lips['common_volumes'];assert [c['CM5_solids_intersected']>0 for c in s['cooling']]==[True,True,False,False,False];assert all(not c['boards']['packed-bias']['other_AABB_overlap'] for c in s['cooling']);assert J(F/'solid.json')['occurrences']==254 and s['all_pairs']==32131
files={p.name:H(p)for p in (C/'films').iterdir()};assert files==s['registered_artifacts'] and len(files)==16
plate=Image.new('RGB',(1320,360),'#17252d');draw=ImageDraw.Draw(plate);views={}
for i,(name,side,rot) in enumerate([('top','top','0,0,0'),('bottom','bottom','0,0,0'),('angled','bottom','32,0,-22')]):
    f=F/(name+'.png');assert H(f)==s['private_imgs'][name];assert not any(msg in (F/(name+'.log')).read_text().lower() for msg in ('failed to load','could not load','unable to load','model not found'))
    with Image.open(f) as im:
        pixels=im.size;assert pixels in ((1264,928),(1280,960)) and all(hi-lo>100 for lo,hi in im.convert('RGB').getextrema());im.thumbnail((440,330));plate.paste(im,(440*i,26))
    draw.text((440*i+10,8),f'{name}   {sha[:12]}   CM5 seated',fill='white');views[name]={'path':str(f),'sha256':H(f),'side':side,'rotate_deg':rot,'zoom':.92,'actual_pixels':pixels}
platefile=F/'inspection.jpg';plate.save(platefile,quality=92);layout=J(F/'bom/summary.json');assert layout['board_sha256']==sha and layout['sheet_sha256']=={p.name:H(p) for p in D.glob('*.kicad_sch')};shutil.copyfile(F/'bom/summary.json',E/'reconciliation.json')
feed=J(W/'feed1/.15.json');drop={}
for mode in ('run_steady','run_1s'):
    dv={(a,b):v for row in feed['case'][mode] for (a,b,_),v in zip(row['branches'],row['actual_drop_mV'])};common=[('J201.2','K301.11'),('K301.12','Q301.3'),('Q301.2','Q900.3'),('Q202.2','Q201.2'),('Q201.3','R201.2'),('R201.1','J201.1')];drop[mode]={n:sum(dv[l] for l in common+leg) for n,leg in [('U500',[('Q900.2','F500.1'),('F500.2','U500.2'),('U500.3','Q202.3')]),('U510',[('Q900.2','U510.7'),('U510.9','Q202.3')])]}
out={'inspection_only':True,'pcb_sha256':sha,'project':'hardware/compact-bias/tidyboard.kicad_pro','sheets':layout['sheet_sha256'],'dru_sha256':H(D/'tidyboard.kicad_dru'),'pro_sha256':H(D/'tidyboard.kicad_pro'),'bom_sha256':H(F/'bom/bom-per-ref.csv'),'system_materials_sha256':H(system),'overlay':{'path':str(F/'assembled.kicad_pcb'),'sha256':H(F/'assembled.kicad_pcb')},'step':{'path':str(F/'native-all.step'),'sha256':H(F/'native-all.step')},'fitted_occurrences':254,'views':views,'plate':{'path':str(platefile),'sha256':H(platefile)},'film_directory':str(C/'films'),'fresh_artifact_digests':files,'warnings_compared':sum(v.values()),'feed_copper_only_J201_to_converter_mV':drop,'limits':'Private timestamped CAM and proprietary views, not fabrication or machine placement outputs. Independent replay may have new digests/paths; compare reconstructed partitions/geometry instead.'};assert out['step']['sha256']==s['private_step_sha256'] and out['overlay']['sha256']==s['overlay'];(E/'private-index.json').write_text(json.dumps(out,indent=2)+'\n');print('Indexed promoted project, 16 CAM artifacts, fitted 254, three private cameras + plate.')

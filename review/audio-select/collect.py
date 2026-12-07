"""Summarize private CAM + mechanical results; archive numerical/text evidence only. Caller provides both reviewed caches."""
import json,sys,gzip,hashlib,collections,re,shutil
from pathlib import Path
W,B=map(Path,sys.argv[1:]);C=W/'finalcam';M=W/'finalfit';A=Path('hardware/audio-select');E=Path('review/audio-select/evidence');get=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();D=get(E/'account.json');h=sha(A/'tidyboard.kicad_pcb');assert h==D['board_sha256'];q=get(M/'solid.json');assert q['native_sha256']==h and not q['unintended_clashes'];J=get(C/'mic-film.json');assert J['board_sha256']==h and J['passed'];cam=(C/'film.log').read_text().splitlines();oldcam=(B/'film.log').read_text().splitlines();assert cam[2:]==oldcam[2:];allchecks={};
for n in ('saved','refill'):
 j=get(C/(n+'.json'));allchecks[n]={k:len(j[k]) for k in ['violations','unconnected_items','schematic_parity']};assert not any(allchecks[n].values())
def erc(p):
 return [(s['path'],v['type'],v['description'],[(i['uuid'],i['description']) for i in v['items']]) for s in get(p)['sheets'] for v in s['violations']]
bef,aft=erc(B/'erc.json'),erc(C/'erc.json');shr={i[3][0][0] for i in bef}&{i[3][0][0] for i in aft};new=[i for i in aft if i[3][0][0] not in shr];gone=[i for i in bef if i[3][0][0] not in shr];
for p in [C/'mic-film.json',C/'cans/can-films.json',C/'cans/fr-films.json',M/'camera.json']:
 shutil.copyfile(p,E/p.name)
for p in [M/'solid.json',C/'register.json',C/'partitions.json',C/'erc.json']:
 with gzip.GzipFile(str(E/(p.stem+'.json.gz')),'wb',mtime=0) as f:f.write(p.read_bytes())
shutil.copyfile(W/'final-mcp.log',E/'mcp.json');bx=q['boxes'];over=lambda b,probe:all(min(a,c)>max(x,z) for x,z,a,c in zip(b[0],probe[0],b[1],probe[1]));g=[[181.9,-185.89,1.60],[185.1,-182.69,100]];m=[[183,-173.05,-3.15],[194.5,-167.95,0.]];images={p.name:sha(p) for p in M.glob('*.png')};summary=dict(sha256=h,checks=allchecks,artwork=cam,baseline_erc=len(bef),actual_erc=len(aft),new_erc=new,removed_erc=gone,netclass_defaults_same_as_baseline=sha(A/'tidyboard.kicad_pro')==sha(Path('hardware/lowz-select/tidyboard.kicad_pro')),mechanical=dict(occurrences=q['occurrences'],baseline_boxes_unchanged=q['unchanged_bbox_registered'],new_phys_intersections=q['unintended_clashes'],primary_pair_boolean_count=q['new_pair_boolean_tests'],installed_nominal_mm=q['z_span'],z_limits=q['z_range'],front_exit_bbox=g,front_blockers=[r for r,b in bx.items() if over(b,g)],mate_handling_bbox=m,rear_handling_bbox_hits=[r for r,b in bx.items() if over(b,m)],private_image_digests=images,limitations='Boxes are conservative occupancy bounds; no physical cable, lid, speaker cavity, finger, boot, sealing, tolerance or chassis model.')),;summary=summary[0];print(json.dumps(summary,indent=2))

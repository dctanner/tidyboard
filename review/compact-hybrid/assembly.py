"""Model-only overlay on actual native. Adopt qualified-by-hash donor *local* model transforms only after checking every numbered local pad and exact FPID. No graphics/poses from another PCB. Private STEP/images outside checkout."""
from pathlib import Path
import csv,re,sys,hashlib,collections,json,gzip,subprocess
import pcbnew as k
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'manufacturing/size25'));from overlay import MODEL,FOOT,registered
H=R/'hardware/compact-hybrid';B=H/'tidyboard.kicad_pcb';W=Path(sys.argv[1]).resolve();assert not W.is_relative_to(R) and not W.exists();W.mkdir(parents=True,mode=0o700);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();old=Path('/var/tmp/pwrcf/fit6');lock=json.loads((R/'review/compact-power/data/assembly.json').read_bytes());assert sha(old/'assembled.kicad_pcb')==lock['overlay'];don=R/'hardware/compact-power/tidyboard.kicad_pcb';assert sha(don)==lock['board_sha256'];b=k.LoadBoard(str(B));d=k.LoadBoard(str(don));fps=lambda x:{f.GetReference():f for f in x.GetFootprints()};F,D=map(fps,(b,d));assert F.keys()==D.keys();delta={row['ref']:row for row in csv.DictReader((H/'delta-parts.csv').open())};sel=list(csv.DictReader((old/'selections.csv').open()));
for row in sel:
 if row['ref'] in delta:row.update(cad_value=delta[row['ref']]['value'],mpn=delta[row['ref']]['mpn'])
with (W/'selections.csv').open('w')as fp:w=csv.DictWriter(fp,fieldnames=sel[0],lineterminator='\n');w.writeheader();w.writerows(sel)
subprocess.run(['python3','-B',str(R/'manufacturing/final/reconcile.py'),'--board',str(B),'--sch',str(B.with_suffix('.kicad_sch')),'--selections',str(W/'selections.csv'),'--out',str(W/'bom')],check=True)
ref=lambda t:re.search(r'^\t\t\(property "Reference" "([^"\n]+)"',t,re.M)[1];clauses={ref(t):MODEL.findall(t) for t in FOOT.findall((old/'assembled.kicad_pcb').read_text())};assert clauses.keys()==F.keys();fits={r['ref']for r in csv.DictReader((W/'bom/bom-per-ref.csv').open()) if r['population']=='fit'}|{'MODULE1'};assert fits==set(lock['items'])=={n for n,z in clauses.items() if z};actual={};expected={};bounds0=json.loads(gzip.decompress((R/'review/compact-route/native/bay/solid-fit.json.gz').read_bytes()))['occurrence_boxes_xyz_y_up_mm'];bounds1=json.loads((R/'review/compact-power/data/solid.json').read_bytes())['boxes'];oldlock=json.loads((R/'review/harness-fuse/asset-lock.json').read_bytes())['placements'];
def pads(f):
 rows=[]
 for p in f.Pads():
  if not p.GetNumber():continue
  x,y=p.GetFPRelativePosition();rows.append((p.GetNumber(),round(x/1000),round(y/1000)*(1 if f.IsFlipped() else -1),*tuple(p.GetSize()),*tuple(p.GetDrillSize())))
 return sorted(rows)
for n in fits:
 f,g=F[n],D[n];assert f.GetFPIDAsString()==g.GetFPIDAsString() and pads(f)==pads(g),n;errs=registered(f,oldlock[n]) if n not in delta else []
 c,=clauses[n];p=Path(re.search(r'\(model "([^"]+)"',c)[1]);
 if n in ('U500','U508'):c=c.replace(str(p),str(H/'mechanical'/p.name));p=H/'mechanical'/p.name;clauses[n]=[c]
 assert sha(p)==lock['items'][n]['sha256'],(n,p);x,y=f.GetPosition();pose=dict(x_mm=x/1e6,y_mm=y/1e6,angle_deg=f.GetOrientationDegrees(),side='bottom' if f.IsFlipped() else 'top');actual[n]=dict(**pose,model_file=p.name,sha256=sha(p),local_pad_count=len(pads(f)),registered_witness_errors_mm=errs,numbered_pad_signature=hashlib.sha256(repr(pads(f)).encode()).hexdigest(),local_model_transform=c.split('\n',1)[1]);
 if n in delta:
  assert f.GetLayer()==g.GetLayer() and f.GetOrientationDegrees()==g.GetOrientationDegrees();dx,dy=f.GetPosition()-g.GetPosition();expected[n]=[[a+dx/1e6,bb-dy/1e6,z]for a,bb,z in bounds1[n]]
 else:expected[n]=bounds0[n]
txt=B.read_text()
def replace(m):
 t=MODEL.sub('',m[0]);return t[:-3]+''.join(clauses[ref(t)])+'\t)\n'
new=FOOT.sub(replace,txt);assert MODEL.sub('',new)==MODEL.sub('',txt);o=W/'assembled.kicad_pcb';o.write_text(new);(W/'expected.json').write_text(json.dumps(expected));(W/'assembly.json').write_text(json.dumps(dict(board_sha256=sha(B),overlay=sha(o),bom_sha256=sha(W/'bom/bom-per-ref.csv'),count=len(actual),omitted_or_unfitted=sorted(F.keys()-fits),models=actual),indent=1)+'\n');print('present',len(actual),'native footprints',len(F),flush=True)

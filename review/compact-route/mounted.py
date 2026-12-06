"""Re-apply only the incumbent's measured, hash-locked per-footprint catalog/CM5
model clauses to the candidate's real native placements; no resynthesised boxes.
Keep all private STEP bodies/board files outside the repository.
"""
from pathlib import Path
import argparse,csv,hashlib,json,re,sys,collections
P=argparse.ArgumentParser();P.add_argument('board',type=Path);P.add_argument('work',type=Path);P.add_argument('source_work',type=Path);a=P.parse_args();B,W,src=a.board.resolve(),a.work.resolve(),a.source_work.resolve();assert not W.exists();W.mkdir(parents=True);root=Path(__file__).resolve().parents[2];sys.path.insert(0,str(root/'manufacturing/size25'));from overlay import FOOT,MODEL,pad_signature,registered;import pcbnew as k
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();L=root/'review/harness-fuse/asset-lock.json';lock=json.loads(L.read_bytes());cov=json.loads((src/'coverage.json').read_bytes());assert cov['lock_sha256']==H(L) and cov['assembled_sha256']==H(src/'assembled.kicad_pcb') and cov['board_sha256']==H(root/'hardware/size25-six/tidyboard.kicad_pcb') and cov['per_ref_sha256']==H(src/'per-ref.csv');ftext=(src/'assembled.kicad_pcb').read_text();ref=lambda t:re.search(r'^\t\t\(property "Reference" "([^"\n]+)"',t,re.M).group(1);clauses={ref(t):MODEL.findall(t) for t in FOOT.findall(ftext)};txt=B.read_text();assert {ref(t) for t in FOOT.findall(txt)}==set(clauses);b=k.LoadBoard(str(B));F={f.GetReference():f for f in b.GetFootprints()};rows=list(csv.DictReader((src/'per-ref.csv').open()));faces=collections.Counter()
for row in rows:
 r=row['ref'];f=F[r];rec=lock['placements'][r];assert f.GetFPIDAsString()==row['footprint'] and pad_signature(f)==rec['pad_sha256'];registered(f,rec);c,=clauses[r];path=Path(re.search(r'\(model "([^"]+)"',c)[1]);data=lock['assets'][rec['asset']];disp={'TO-220-render-trim.step':'trimmed_to220_display_sha256','JST-VH-display-tin.step':'tin_vh_display_sha256','CM5R5-display-soldermask.step':'cm5_display_sha256'};expect=cov[disp[path.name]] if path.name in disp else data['sha256'];assert path.is_file() and H(path)==expect;row.update(side='bottom' if f.IsFlipped() else 'top',x_mm=f.GetPosition().x/1e6,y_mm=f.GetPosition().y/1e6,angle_deg=f.GetOrientationDegrees());pp=next((p for p in f.Pads() if p.GetNumber()==row['pad']),next(iter(f.Pads())));row.update(pad_x_mm=pp.GetPosition().x/1e6,pad_y_mm=pp.GetPosition().y/1e6);faces[row['side']]+=1
assert len(rows)==247 and set(lock['placements'])=={r['ref']for r in rows}=={r for r,v in clauses.items() if v};assert all(len(v)==1 for v in clauses.values() if v)
def sub(m):
 t=MODEL.sub('',m[0]);return t[:-3]+''.join(clauses[ref(t)])+'\t)\n'
new=FOOT.sub(sub,txt);assert MODEL.sub('',new)==MODEL.sub('',txt);out=W/'assembled.kicad_pcb';out.write_text(new)
with (W/'per-ref.csv').open('w',newline='') as fp:w=csv.DictWriter(fp,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
(W/'coverage.json').write_text(json.dumps(dict(board_sha256=H(B),assembled_sha256=H(out),bom_sha256=cov['bom_sha256'],per_ref_sha256=H(W/'per-ref.csv'),count=len(rows),faces=faces,lock_sha256=H(L),same_model_only_overlay_source=H(src/'assembled.kicad_pcb')),indent=2)+'\n')

"""Frozen native-ID delta. Apply ONLY to a new sibling project; preserve unrelated capacitor/connector edits. Refuses changed local preimages, duplicate IDs, new-file name conflicts, ambiguous old MPN and failed all-severity native checks. A passing electrical layout still needs fresh integrated assembly/CAM and design review."""
from pathlib import Path
import argparse,csv,hashlib,re,collections,shutil,subprocess,tempfile,math
import pcbnew as k
D=Path(__file__).resolve().parent;R=D.parents[1];base=R/'hardware/compact-bias';eco=R/'hardware/lowz-fets';pcb='tidyboard.kicad_pcb';sch='battery.kicad_sch';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(base/pcb)=='3c86722b557f1884ef71759fcf28bfdc8a7883137e9f35340b10590256b0212a' and sha(eco/pcb)=='707e7a9b89187384c3c45752d8da1ec94c75453cfd7d3f09c7d40b7a4badb887'
p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('new_project',type=Path);args=p.parse_args();src=args.source.resolve();dst=args.new_project.resolve();assert dst.parent==src.parent and not dst.exists() and dst!=src and dst.parent.is_dir();srcpcb=sha(src/pcb)
rx=re.compile(r'^\t\((footprint|segment|via|gr_text|gr_text_box)\b.*?^\t\)\n',re.M|re.S);uid=re.compile(r'^\t\t\(uuid "?([^"\s\)]+)',re.M)
def items(t):
 out={}
 for m in rx.finditer(t):
  i=uid.search(m[0])[1];o=(m[1],m[0]);assert i not in out or out[i]==o,('nonidentical repeated native ID',i);out[i]=o
 return out
texts=[(d/pcb).read_text() for d in [base,eco,src]];a,b,s=map(items,texts);add=b.keys()-a.keys();cut=a.keys()-b.keys();mod={i for i in b.keys()&a.keys() if a[i]!=b[i]};assert collections.Counter(b[i][0] for i in add)=={'segment':478,'via':100} and collections.Counter(a[i][0] for i in cut)=={'segment':3} and collections.Counter(b[i][0] for i in mod)=={'segment':3,'gr_text':2,'footprint':5}
# The synthesized placement uses 5 µm location and 2 µm route-anchor guard bands. Frozen replacements additionally require exact old bytes: rounding/deleting an existing track end is NOT a harmless translation.
assert not (set(add)&s.keys()),'already applied or colliding new native UUIDs'
for i in mod|cut:assert s.get(i)==a[i],('local native item changed; manual resolution required',i)
def replace(m):
 i=uid.search(m[0])[1];return '' if i in cut else b[i][1] if i in mod else m[0]
new=rx.sub(replace,texts[2]);assert new.endswith(')\n');new=new[:-2]+''.join(o[1] for i,o in b.items() if i in add)+')\n'
ss=(src/sch).read_text();bl=(base/sch).read_text().splitlines(True);el=(eco/sch).read_text().splitlines(True);assert len(bl)==len(el);changed=[(x,y) for x,y in zip(bl,el) if x!=y];assert len(changed)==5
for x,y in changed:assert ss.count(x)==1,('schematic preimage missing',x[:200]);ss=ss.replace(x,y)
assets=['mechanical/TI-Q5B.step','TidyJoined.pretty/TI_Q5B_GDS.kicad_mod'];assert all(not (src/o).exists() or sha(src/o)==sha(eco/o) for o in assets)
# Preserve receiver BOM data (the 5-row footprint/part delta is from the frozen article); for a receiver without per-ref BOM, seed only when its source SHA is exactly the original compact-bias board.
bom=src/'bom-per-ref.csv'
if not bom.exists():assert srcpcb==sha(base/pcb),'receiver must supply its own nonbaseline per-ref BOM';bom=D.parent/'compact-bias/evidence/bom-per-ref.csv'
rows=list(csv.DictReader(bom.open()));repl={r['ref']:r for r in csv.DictReader((eco/'bom-per-ref.csv').open()) if r['value']=='CSD18540Q5B'};assert len(repl)==5
for r in rows:
 if r['ref'] in repl:
  assert r['candidate_mpn']=='CSD18535KCS' and r['footprint']=='TidyJoined:TO-220-3_Vertical';r.update(repl.pop(r['ref']))
assert not repl
with tempfile.TemporaryDirectory(prefix='.lowz-fets-merge-',dir=dst.parent) as temp:
 t=Path(temp);out=t/'project';shutil.copytree(src,out,ignore=shutil.ignore_patterns('*.kicad_prl','*-backups','.DS_Store','*.lck'));(out/pcb).write_text(new);(out/sch).write_text(ss)
 # Hierarchical sibling libs use ${KIPRJMOD}/../...; resolve them only inside the private staging directory.
 for lib in ('outputs','battery','guard','servo','carrier','usb-argo'):
  if (src.parent/lib).is_dir():(t/lib).symlink_to(src.parent/lib,target_is_directory=True)
 for name in assets:shutil.copyfile(eco/name,out/name)
 with (out/'bom-per-ref.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
 board=k.LoadBoard(str(out/pcb));assert board.GetCopperLayerCount()==6;board.BuildConnectivity();k.ZONE_FILLER(board).Fill(board.Zones());assert k.SaveBoard(str(out/pcb),board)
 subprocess.run(['kicad-cli','pcb','drc','--severity-all','--schematic-parity','--exit-code-violations','--format','json','-o',str(t/'report.json'),str(out/pcb)],check=True);(out/'tidyboard.kicad_prl').unlink(missing_ok=True);assert sha(src/pcb)==srcpcb;out.rename(dst)
print('Merged into',dst,sha(dst/pcb),'; no production release. Run full integrated CAM and fitted STEP; update receiver-local README.')

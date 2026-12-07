"""Exact assembly overlay; no changes to source board. Render proprietary assets only in separate scratch."""
from pathlib import Path
import os,csv,json,hashlib,sys,subprocess,math
import pcbnew as k
from shapely.geometry import Polygon,box
D=Path(__file__).resolve().parent;R=D.parents[1];H=R/'hardware/compact-first-bay';W=Path(sys.argv[1]).resolve();assert not W.is_relative_to(R);W.mkdir(exist_ok=True,parents=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();oldp=Path('/var/tmp/compact-first-layout/model-bay-plus/assembled.kicad_pcb');base=oldp;assert sha(oldp)=='00999a6803de822a6913f1b47b6c33a63748931b224800024a735a71c1b4d4ff';B=H/'tidyboard.kicad_pcb';a,b,old=[k.LoadBoard(str(x))for x in [base,B,oldp]];rd=lambda f:list(csv.DictReader(f.open()));delta={p['ref']:p for p in rd(H/'bias-parts.csv')};sel=rd(R/'review/harness-fuse/bom/selections.csv');fitted={p['ref'] for p in sel}|set(delta);sel=[p for p in sel if p['ref']not in delta]
for r,p in delta.items():
 manuf='Texas Instruments' if r.startswith('U') else 'Murata' if r.startswith('C') else 'Susumu' if r in ('R500','R501') else 'Yageo';sel.append(dict(ref=r,cad_value=p['value'],footprint=p['footprint'],manufacturer=manuf,mpn=p['mpn'],basis='drawing-specific engineering candidate',lcsc='',needs='HOLD. Check ordering, biased C/ESR, solderland/stencil and hot operation.'))
with (W/'selections.csv').open('w')as f:w=csv.DictWriter(f,sel[0].keys());w.writeheader();w.writerows(sel)
subprocess.run(['python3',str(R/'manufacturing/final/reconcile.py'),'--board',str(B),'--sch',str(B.with_suffix('.kicad_sch')),'--out',str(W/'bom'),'--selections',str(W/'selections.csv')],check=True)
fp=lambda q:{f.GetReference():f for f in q.GetFootprints()};aa,bb,cc=map(fp,[a,b,old]);assert set(bb)==set(aa)|set(delta) and not set(aa)&set(delta);plants={};yard=lambda f:Polygon([(pt.x/1e6,pt.y/1e6)for pt in f.GetCourtyard(f.GetLayer()).COutline(0).CPoints()]);areas=[sum(yard(f).area for r,f in bank.items() if r in delta)for bank in [aa,bb]]
for r,f in bb.items():
 if r not in delta:
  ref=cc[r];assert f.GetPosition()==ref.GetPosition() and f.GetLayer()==ref.GetLayer() and f.GetFPIDAsString()==ref.GetFPIDAsString() and abs(f.GetOrientationDegrees()-ref.GetOrientationDegrees())<1e-5,r;chosen=list(ref.Models());basis='registered prior exact-revision asset; unchanged pose'
 else:chosen=list(f.Models());basis='drawing-derived overmold and terminal approximation' if r in ('U500','U508')else 'standard package-family model; electrical MPN differs by value'
 chosen0=[]
 for z in chosen:
  p=Path(z.m_Filename.replace('${KIPRJMOD}',str(H)).replace('${KICAD10_3DMODEL_DIR}','/usr/share/kicad/3dmodels').replace('${KICAD9_3DMODEL_DIR}','/usr/share/kicad/3dmodels'));assert p.is_file(),p;zz=k.FP_3DMODEL();zz.m_Filename=str(p);zz.m_Offset=z.m_Offset;zz.m_Scale=z.m_Scale;zz.m_Rotation=z.m_Rotation;chosen0.append(zz)
 if chosen0:plants[r]=dict(asset=Path(chosen0[0].m_Filename).name,sha256=sha(Path(chosen0[0].m_Filename)),xy=[f.GetPosition().x/1e6,f.GetPosition().y/1e6],rot=f.GetOrientationDegrees(),side=f.GetLayerName(),basis=basis)
 f.Models().clear()
 for z in chosen0:f.Models().push_back(z)
assert set(plants)==fitted|{'MODULE1'},(set(plants)-(fitted|{'MODULE1'}),(fitted|{'MODULE1'})-set(plants));ov=W/'assembled.kicad_pcb';k.SaveBoard(str(ov),b);(W/'assembly.json').write_text(json.dumps(dict(board_sha256=sha(B),before='495d08ae8bc5ee858ee6e3cd4400dd5c9974f6f3f950bbb17d2bfcf2b38d9c0d',overlay=sha(ov),items=plants,delta=list(delta),new_placements=len(fitted)-246,yards_mm2_before_after=areas),indent=1)+'\n');print('modeled',len(plants),'yard mm² before/after',areas)

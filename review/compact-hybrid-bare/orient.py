"""Check the render-only assembly against the exact native poses, marks/terminal witnesses and fitted model assets. No placement order authorization."""
from pathlib import Path
import re,json,csv,hashlib,sys,math
import pcbnew as k
R=Path.cwd();sys.path.insert(0,str(R/'manufacturing/size25'));from overlay import registered,pad_signature,MODEL,FOOT,sha
W=Path(sys.argv[1]);B=R/'hardware/compact-first-bay/tidyboard.kicad_pcb';b=k.LoadBoard(str(B));v=k.LoadBoard(str(W/'assembled.kicad_pcb'));bank=lambda br:{p.GetReference():p for p in br.GetFootprints()};a,c=bank(b),bank(v);assert set(a)==set(c);A=json.load((W/'assembly.json').open());lock=json.load((R/'review/harness-fuse/asset-lock.json').open());cov=json.load((R/'review/harness-fuse/proof/coverage.json').open());rows=list(csv.DictReader((W/'bom/bom-per-ref.csv').open()));fitted={r['ref'] for r in rows if r['population']=='fit'}|{'MODULE1'};proof={}
for r,f in a.items():
 q=c[r];assert (q.GetOrientationDegrees(),q.GetLayer(),q.GetPosition(),pad_signature(q))==(f.GetOrientationDegrees(),f.GetLayer(),f.GetPosition(),pad_signature(f));mods=list(q.Models());assert len(mods)==int(r in fitted)
 if not mods:continue
 m=mods[0];p=Path(m.m_Filename);digest=sha(p);assert digest==A['items'][r]['sha256'];recipe=lock['placements'].get(r);err=[]
 if recipe:
  assert pad_signature(f)==recipe['pad_sha256'];err=registered(f,recipe);expected={'MODULE1':cov['cm5_display_sha256'],'J401':cov['tin_vh_display_sha256']}.get(r,cov['trimmed_to220_display_sha256'] if recipe['asset']=='library:TO-220-3_Vertical' else lock['assets'][recipe['asset']]['sha256']);assert expected==digest,r
 elif r=='U508':
  # Drawing-derived VCD0009A 3D contact centre coordinates in package Y-up. Non-round ledges have deliberately asymmetric pad anchors.
  landmarks=[(str(i),x,y,.18)for i,(x,y)in enumerate([(-.85,.72),(0,-.35),(-.75,-1.),(-.25,-1.08),(.25,-1.08),(.75,-1.),(.75,.72),(-.25,.85),(.175,.135)],1)];err=registered(f,dict(offset=[0,0,0],rotate=[0,0,0],scale=[1,1,1],landmarks=landmarks));assert 'VCD0009A' in p.name
 else:
  assert r.startswith(('R','C')) and f.GetFPIDAsString().split(':')[1].split('_')[1] in p.name and {p.GetNumber() for p in f.Pads()}=={'1','2'};assert all(abs(x)<1e-6 for v in (m.m_Offset,m.m_Rotation) for x in (v.x,v.y,v.z));assert all(abs(x-1)<1e-6 for x in (m.m_Scale.x,m.m_Scale.y,m.m_Scale.z));assert abs(f.FindPadByNumber('1').GetFPRelativePosition().y)<1000 and f.FindPadByNumber('1').GetFPRelativePosition().x<0<f.FindPadByNumber('2').GetFPRelativePosition().x
 proof[r]=dict(asset=p.name,sha256=digest,side='bottom' if f.IsFlipped() else 'top',deg=f.GetOrientationDegrees(),max_model_pad_witness_mm=max(err,default=None),kind=recipe['asset'] if recipe else 'package/drawing; engineering model')
assert proof.keys()==fitted and len(proof)==254
# Non-model canonical text may reorder board settings on pcbnew serialization. Compare source + overlay by exact native record rather than assigning a source hash to the overlay.
key=lambda f:re.search(r'\(property "Reference" "([^"\n]+)"',f)[1];xt,yt=B.read_text(),(W/'assembled.kicad_pcb').read_text();xf={key(t):MODEL.sub('',t) for t in FOOT.findall(xt)};yf={key(t):MODEL.sub('',t) for t in FOOT.findall(yt)};assert xf==yf
out=dict(board=sha(B),overlay=sha(W/'assembled.kicad_pcb'),registered=proof,excluded={r['ref']:r['population'] for r in rows if r['population']!='fit'}|{r:'mechanical bore'for r in ['H1','H2','H3','H4']},limits='Inherited correct source/orientation, selected asset and footprint signature, drawing and package witnesses; generic ceramic heights/package variants and pick-and-place frame still require assembler verification.')
(W/'orientation.json').write_text(json.dumps(out,indent=1)+'\n')

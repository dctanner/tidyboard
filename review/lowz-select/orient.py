"""Check the render-only assembly against the exact native poses, marks/terminal witnesses and fitted model assets. No placement order authorization."""
from pathlib import Path
import re,json,csv,hashlib,sys,math
import pcbnew as k
R=Path.cwd();sys.path.insert(0,str(R/'manufacturing/size25'));from overlay import registered,pad_signature,MODEL,FOOT,sha
W=Path(sys.argv[1]);B=R/'hardware/lowz-select/tidyboard.kicad_pcb';b=k.LoadBoard(str(B));v=k.LoadBoard(str(W/'assembled.kicad_pcb'));bank=lambda br:{p.GetReference():p for p in br.GetFootprints()};a,c=bank(b),bank(v);assert set(a)==set(c);A=json.load((W/'items.json').open());lock=json.load((R/'review/harness-fuse/asset-lock.json').open());cov=json.load((R/'review/harness-fuse/proof/coverage.json').open());rows=list(csv.DictReader((W.parent/'bom/bom-per-ref.csv').open()));fitted={r['ref'] for r in rows if r['population']=='fit'}|{'MODULE1'};proof={}
for r,f in a.items():
 q=c[r];assert (q.GetOrientationDegrees(),q.GetLayer(),q.GetPosition(),pad_signature(q))==(f.GetOrientationDegrees(),f.GetLayer(),f.GetPosition(),pad_signature(f));mods=list(q.Models());assert len(mods)==int(r in fitted)
 if not mods:continue
 m=mods[0];p=Path(m.m_Filename);digest=sha(p);assert digest==A['items'][r]['model_sha256'];recipe=lock['placements'].get(r);err=[]
 if r in set(A['changed'])-{'C911','D902'}:
  recipe=None
  assert all(abs(x-1)<1e-6 for x in (m.m_Scale.x,m.m_Scale.y,m.m_Scale.z));assert all(abs(x)<1e-6 for x in (m.m_Rotation.x,m.m_Rotation.y,m.m_Rotation.z,m.m_Offset.x,m.m_Offset.y));assert abs(m.m_Offset.z-(.075 if r.startswith('Q') else 0))<1e-6
  if r in ('Q101','Q102'):
   assert p.name=='SiSS76LDN.step';marks=[('1',-1.435,-.990,.001),*[('3',-1.435,y,.001)for y in (.990,.330,-.330)],*[('2',1.55,y,.001)for y in (.990,.330,-.330,-.990)]]
  elif r.startswith('Q'):
   assert p.name=='TI-Q5B.step'; marks=[('1',-2.72,-1.905,.051),*[('3',-2.72,y,.051) for y in (1.905,.635,-.635)],*[('2',2.665,y,.50) for y in (1.905,.635,-.635,-1.905)]]
  else:
   wanted={'C510':'CP_Elec_6.3x7.7.step','C560':'CP_Elec_6.3x7.7.step','C526':'CP_Elec_6.3x5.8.step','C561':'CP_Elec_6.3x5.8.step','C562':'C_1206_3216Metric.step'}; assert p.name==wanted[r];dx=1.475 if r=='C562' else 2.7;marks=[('1',-dx,0,.001),('2',dx,0,.001)]
  err=registered(f,dict(offset=[0,0,0],rotate=[0,0,0],scale=[1,1,1],landmarks=marks))
 elif recipe:
  assert pad_signature(f)==recipe['pad_sha256'];err=registered(f,recipe);expected={'MODULE1':cov['cm5_display_sha256'],'J401':cov['tin_vh_display_sha256']}.get(r,cov['trimmed_to220_display_sha256'] if recipe['asset']=='library:TO-220-3_Vertical' else lock['assets'][recipe['asset']]['sha256']);assert expected==digest,r
 elif r=='U508':
  # Drawing-derived VCD0009A 3D contact centre coordinates in package Y-up. Non-round ledges have deliberately asymmetric pad anchors.
  landmarks=[(str(i),x,y,.18)for i,(x,y)in enumerate([(-.85,.72),(0,-.35),(-.75,-1.),(-.25,-1.08),(.25,-1.08),(.75,-1.),(.75,.72),(-.25,.85),(.175,.135)],1)];err=registered(f,dict(offset=[0,0,0],rotate=[0,0,0],scale=[1,1,1],landmarks=landmarks));assert 'VCD0009A' in p.name
 else:
  assert r.startswith(('R','C')) and f.GetFPIDAsString().split(':')[1].split('_')[1] in p.name and {p.GetNumber() for p in f.Pads()}=={'1','2'};assert all(abs(x)<1e-6 for v in (m.m_Offset,m.m_Rotation) for x in (v.x,v.y,v.z));assert all(abs(x-1)<1e-6 for x in (m.m_Scale.x,m.m_Scale.y,m.m_Scale.z));assert abs(f.FindPadByNumber('1').GetFPRelativePosition().y)<1000 and f.FindPadByNumber('1').GetFPRelativePosition().x<0<f.FindPadByNumber('2').GetFPRelativePosition().x
 proof[r]=dict(asset=p.name,sha256=digest,side='bottom' if f.IsFlipped() else 'top',deg=f.GetOrientationDegrees(),max_model_pad_witness_mm=max(err,default=None),kind=recipe['asset'] if recipe else 'package/drawing; engineering model')
assert proof.keys()==fitted and len(proof)==257
# Non-model canonical text may reorder board settings on pcbnew serialization. Compare source + overlay by exact native record rather than assigning a source hash to the overlay.
key=lambda f:re.search(r'\(property "Reference" "([^"\n]+)"',f)[1];xt,yt=B.read_text(),(W/'assembled.kicad_pcb').read_text();xf={key(t):MODEL.sub('',t) for t in FOOT.findall(xt)};yf={key(t):MODEL.sub('',t) for t in FOOT.findall(yt)};# Rotated radial artwork is reserialized by KiCad. Permit coordinate rounding only on identified C911 *silk lines*: no pad, board copper, footprint pose or other clause may differ.
rounding=[]
if xf!=yf:
 assert {r for r in xf if xf[r]!=yf[r]}=={'C911'};lines=xf['C911'].splitlines();other=yf['C911'].splitlines();assert len(lines)==len(other)
 for i,(a0,a1)in enumerate(zip(lines,other)):
  if a0==a1:continue
  assert a0.strip().startswith(('(start ','(end ')) and a0.split()[0]==a1.split()[0];aa,bb=([float(x)for x in re.findall(r'-?\d+\.?\d*',v)]for v in (a0,a1));assert len(aa)==len(bb)==2 and max(abs(x-y)for x,y in zip(aa,bb))<=.000001001;block='\n'.join(lines[max(0,i-2):i+14]);assert '(fp_line' in block and '(layer "B.SilkS")'in block;rounding.append([i,a0.strip(),a1.strip()])
out=dict(only_serialized_nonmodel_differences_C911_silk_nm=rounding,board=sha(B),overlay=sha(W/'assembled.kicad_pcb'),registered=proof,excluded={r['ref']:r['population'] for r in rows if r['population']!='fit'}|{r:'mechanical bore'for r in ['H1','H2','H3','H4']},limits='Inherited correct source/orientation, selected asset and footprint signature, drawing and package witnesses; generic ceramic heights/package variants and pick-and-place frame still require assembler verification.')
(W/'orientation.json').write_text(json.dumps(out,indent=1)+'\n')

"""Insert bound first-party layer table; center foil remap is deliberate. Do not reuse 6L artwork. Each three-ply 2116 dielectric is recorded as the combined pressed gap; ply-by-ply values are in the template."""
from pathlib import Path
import json,hashlib,re
P=Path(__file__).with_name('JLC08161H-3313.json'); SHA='b7dbfb8ef0690856b6e62f69cbf194bf570184a43a362e28011203870dc2c629';assert hashlib.sha256(P.read_bytes()).hexdigest()==SHA
T=json.loads(P.read_text());assert T['templateName']=='JLC08161H-3313' and T['stencilLayer']==8
MET=[.035,.0152,.0152,.0152,.0152,.0152,.0152,.035];GAPS=[[('prepreg','3313',.0994,4.1)],[('core','FR4',.1,4.6)],[('prepreg','2116',d,4.16) for d in (.1164,.124,.1164)],[('core','FR4',.3,4.6)],[('prepreg','2116',d,4.16) for d in (.1164,.124,.1164)],[('core','FR4',.1,4.6)],[('prepreg','3313',.0994,4.1)]]
assert abs(sum(MET)+sum(d[2] for g in GAPS for d in g)-T['compressionThickness'])<1e-8
MAP={'In2.Cu':'In3.Cu','In3.Cu':'In4.Cu','In4.Cu':'In6.Cu'}
def stack(txt):
 # Remap layers even in zone layer lists, then reconstruct layer table and dielectric records.
 txt=re.sub(r'"In[234]\.Cu"',lambda m:'"'+MAP[m[0][1:-1]]+'"',txt);t=txt.index('\t\t(4 "In1.Cu"');u=txt.index('\t\t(2 "B.Cu"',t);txt=txt[:t]+''.join(f'\t\t({2*i+2} "In{i}.Cu" signal "Inner{i}")\n' for i in range(1,7))+txt[u:];t=txt.index('\t\t\t(layer "F.Cu"');u=txt.index('\t\t\t(layer "B.Mask"',t);ls=[]
 for i,name in enumerate(['F.Cu',*[f'In{j}.Cu' for j in range(1,7)],'B.Cu']):
  ls.append(f'(layer "{name}" (type "copper") (thickness {MET[i]}))');
  if i<7:
   ds=GAPS[i];s=f'(layer "dielectric {i+1}" (type "{ds[0][0]}")';
   typ,mat,_,er=ds[0];th=round(sum(x[2] for x in ds),6);mat=('3313 / JLC08161H-3313' if mat=='3313' else mat) if len(ds)==1 else mat+'*3';s+=f' (thickness {th}) (material "{mat}") (epsilon_r {er}) (loss_tangent 0.02)'
   ls.append(s+')')
 return txt[:t]+''.join('\t\t\t'+l+'\n' for l in ls)+txt[u:]

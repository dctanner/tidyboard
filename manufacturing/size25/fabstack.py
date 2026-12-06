"""Strict ordinary stack contracts, pinned to named supplier table extracts. No network or orders.
Only canonical KiCad 10 Protel-extension outputs are supported; reject ambiguous CAM.
"""
from pathlib import Path
import json,re,hashlib,math
HERE=Path(__file__).resolve().parent
TABLES=HERE
import sys
sys.path.insert(0,str(HERE.parents[1]/'hardware/tidyboard/tools'))

def require(ok,msg):
    if not ok: raise ValueError(str(msg))

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def recipe(n):
    require(n in (6,8),'only 6 or 8 copper layers')
    name=f'JLC0{n}161H-3313'; r=json.loads((TABLES/(name+'.json')).read_text())
    require(r['enableFlag'] and r['showName']==r['templateName']==name and (r['stencilLayer'],r['stencilPly'],r['cuprumThickness'],r['insideCuprumThickness'])==(n,1.6,1,.5),'supplier stack row')
    a=[]
    def mm(x):return float(x.removesuffix('mm'))
    def add(kind,mat,h):
        if kind=='prepreg' and a[-1][:2]==(kind,mat):a[-1]=(kind,mat,round(a[-1][2]+mm(h),8))
        else:a.append((kind,mat,mm(h)))
    for q in sorted(r['iaminationList'],key=lambda d:d['sort']):
        d=json.loads(q['content'])
        if 'preThickness' in d:add('prepreg',d['preMaterialType'].split('*')[0],d['preThickness'])
        elif 'LineThickness' in d:add('copper','',d['LineThickness'])
        else:
            add('copper','',d['coreBoardThickness1']);add('core','FR4',d['coreBoardThickness2']);add('copper','',d['coreBoardThickness3'])
    require(len(a)==2*n-1 and abs(sum(e[2] for e in a)-r['compressionThickness'])<1e-9,'supplier lamination reconstruction')
    return name,a

def names(n):return ['F.Cu',*(f'In{i}.Cu' for i in range(1,n-1)),'B.Cu']
def exts(n):return ['gtl',*(f'g{i}' for i in range(1,n-1)),'gbl']

def native(board):
    from sexpr import load,kid,kids,val
    d=load(board); layers=[val(v[1]) for v in kid(d,'layers')[1:] if val(v[1]).endswith('.Cu')]; n=len(layers);name,a=recipe(n); require(layers==names(n),'native enabled copper order')
    s=kid(kid(d,'setup'),'stackup'); rows=[v for v in kids(s,'layer') if val(v[1]).endswith('.Cu') or val(v[1]).startswith('dielectric ')];require(len(rows)==len(a) and kid(s,'dielectric_constraints')[1]=='yes' and float(kid(kid(d,'general'),'thickness')[1])==1.6,'missing controlled 1.6 mm stack')
    masks=[(val(v[1]),float(kid(v,'thickness')[1])) for v in kids(s,'layer') if val(v[1]) in ('F.Mask','B.Mask')];require(masks==[('F.Mask',.01524),('B.Mask',.01524)],'outer mask geometry differs from reviewed field-model assumption')
    for i,(v,(kind,material,h)) in enumerate(zip(rows,a)):
        require(val(kid(v,'type')[1])==kind and abs(float(kid(v,'thickness')[1])-h)<1e-8,('stack kind/thickness',i,v,h))
        if kind=='copper':require(val(v[1])==layers[i//2],('stack layer order',i))
        else:
            mat=val(kid(v,'material')[1]);require(material in mat and float(kid(v,'epsilon_r')[1])=={'3313':4.1,'2116':4.16,'FR4':4.6}[material],('material/model Dk mismatch',i,mat))
    if n==8:
        tag=any(len(v)>=3 and val(v[1])=='FabStack' and val(v[2])==name for v in kids(d,'property')) or any(name in val(m[1]) for v in rows for m in kids(v,'material'));require(tag,'8L must explicitly declare FabStack='+name)
    z=0; planes=[]
    for t,_,h in a:
        if t=='copper': planes.append(z+h/2)
        z+=h
    return dict(name=name,layers=layers,mm_center_depths_from_L1=[round(h-planes[0],7) for h in planes],copper_mm=[h for t,_,h in a if t=='copper'],dielectric_mm=[h for t,_,h in a if t!='copper'])

def one(d,g):
    fs=list(Path(d).glob(g));require(len(fs)==1,(g,[p.name for p in fs]));return fs[0]

def files(cam,n=None):
    cam=Path(cam);jobfile=one(cam,'*.gbrjob');j=json.loads(jobfile.read_text());spec=j['GeneralSpecs'];m=spec['LayerNumber'];require(m in (6,8) and n in (None,m),'wrong gbrjob layer count');rec=recipe(m)[1];require(spec['BoardThickness']==1.6 and spec['ImpedanceControlled'] is True,'gbrjob stack spec')
    rows=[r for r in j['MaterialStackup'] if r['Type'] in ('Copper','Dielectric')];require(len(rows)==len(rec),'wrong gbrjob material count')
    for r,(t,mat,h) in zip(rows,rec):require(r['Type']==('Copper' if t=='copper' else 'Dielectric') and abs(r['Thickness']-h)<.000051 and (not mat or mat in r['Material']),'wrong gbrjob stack '+str(r))
    masks=[v.get('Thickness') for v in j['MaterialStackup'] if v['Type']=='SolderMask'];require(len(masks)==2 and all(isinstance(v,(int,float)) and abs(v-.01524)<.000051 for v in masks),'gbrjob mask thickness')
    copper=exts(m); seen=set();attrs={p['Path']:p for p in j['FilesAttributes']}; require(len(attrs)==len(j['FilesAttributes']),'duplicate job path'); meta={'gtp':'SolderPaste,Top','gbp':'SolderPaste,Bot','gto':'Legend,Top','gbo':'Legend,Bot','gts':'SolderMask,Top','gbs':'SolderMask,Bot','gm1':'Profile'}
    for i,e in enumerate(copper):meta[e]=f'Copper,L{i+1},'+('Top' if i==0 else 'Bot' if i==m-1 else 'Inr')
    for e,kind in meta.items():
        p=one(cam,'*.'+e);r=attrs[p.name];req='Negative' if e in ('gts','gbs') else 'Positive';require(r['FilePolarity']==req and r['FileFunction']==kind,('job identity',e,r)); actual=re.findall(r'^%TF.FileFunction,(.*?)\*%$',p.read_text(),re.M);require([k.lower() for k in actual]==[(kind.replace('SolderPaste','Paste')+(',NP' if e=='gm1' else '')).lower()],('X2 identity',e,actual));seen.add(p.name)
    require(set(attrs)==seen,'unlisted/missing film');seen.add(jobfile.name)
    for typ,prefix in [('PTH','Plated'),('NPTH','NonPlated')]:
        p=one(cam,'*-'+typ+'.drl');require(re.findall(r'^; #@! TF.FileFunction,(.*)$',p.read_text(),re.M)==[f'{prefix},1,{m},{typ}'],('drill span or plating',p));seen.add(p.name)
    require(set(p.name for p in cam.iterdir())==seen,'unexpected files in fresh CAM directory');return copper

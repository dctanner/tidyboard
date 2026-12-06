#!/usr/bin/env python3
"""Apply the locked render-only model recipe to an arbitrary candidate of this assembly.
Input must be KiCad 10 native PCB, native reconciled per-ref BOM. Only model clauses
are replaced, in a new file OUTSIDE the repo. Fails on asset drift/missing coverage.
"""
import argparse,csv,hashlib,json,math,os,re,subprocess
from collections import Counter
from pathlib import Path
import pcbnew as K
ADAPT=Path(__file__).resolve().parent
HERE=ADAPT.parents[1]/'review/render-assets'
ROOT=HERE.parents[1]
import sys
sys.path.append(str(HERE));from revision import ECO,lock_for
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def csvrows(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))
def vec(p):return (p.x/1e6,p.y/1e6)
def rotate(p,deg):
    a=math.radians(deg);c,s=math.cos(a),math.sin(a);x,y=p;return (c*x-s*y,s*x+c*y)
def pad_signature(f):
    # PCB file stores back pads already reflected in local Y. Undo only that
    # reflection, not the arbitrary board placement/orientation. Quantize to 1 um.
    pts=[]
    for p in f.Pads():
        x,y=vec(p.GetFPRelativePosition());pts.append([p.GetNumber(),round(x*1000),round(y*(1000 if f.IsFlipped() else -1000)),*(round(t*1000) for t in vec(p.GetSize())),*(round(t*1000) for t in vec(p.GetDrillSize()))]);
    return hashlib.sha256(json.dumps(sorted(pts),separators=(',',':')).encode()).hexdigest()
def world(f,p):
    x,y=p;dx,dy=rotate((x,-y if f.IsFlipped() else y),f.GetOrientationDegrees());a,b=vec(f.GetPosition());return (a+dx,b-dy)
def nearest(f,number,p):
    return min(math.dist(p,vec(q.GetPosition())) for q in f.Pads() if q.GetNumber()==number)
def registered(f,recipe):
    ox,oy,_=recipe['offset'];rx,ry,rz=recipe['rotate'];sx,sy,sz=recipe['scale'];require(rx==ry==0,'unsupported witness rotation');errors=[]
    for number,x,y,tol in recipe.get('landmarks',[]):
        dx,dy=rotate((sx*x,sy*y),-rz);p=world(f,(ox+dx,oy+dy));e=nearest(f,number,p);require(e<=tol+1e-5,f'{f.GetReference()}.{number}: model to land {e:.3f} > {tol:.3f} mm');errors.append(round(e,4))
    return errors

def cm5_display(source,work):
    # Private, COLOR ONLY. The official CM5R5 STEP draws bare dielectric cream,
    # not the production green solder mask. Exactly one presentation entity
    # styles the DIELECTRIC body. Nothing in its BREP or transforms is changed.
    data=source.read_bytes();require(hashlib.sha256(data).hexdigest()=='6adc64e5f69b2799b65d56c94b3543bad136fa4191cadaba0aa0e49fa345598f','unexpected CM5 source');old=b"#213176=COLOUR_RGB('',0.988235294818878,1.0,0.839215695858002);";new=b"#213176=COLOUR_RGB('',0.055,0.31,0.16);";require(data.count(old)==1 and b"#10992=STYLED_ITEM('',(#30945),#23456);" in data and b"#179607=FILL_AREA_STYLE_COLOUR('',#213176);" in data,'CM5 presentation witness');display=work/'CM5R5-display-soldermask.step';display.write_bytes(data.replace(old,new));return display

def display_vh(p,work):
    # JST B2P-VH (LF)(SN) maker sheet p3: post is copper-undercoated tin, not
    # the yellow/gold finish of the catalog family model. Replace only that RGB.
    src=p.read_bytes();old=b"COLOUR_RGB ( '',0.9490196078431372140, 0.7607843137254901578, 0.1803921568627450955 )";new=b"COLOUR_RGB ( '',0.72, 0.74, 0.75 )";require(src.count(old)==100,'unexpected VH material assignments');out=work/'JST-VH-display-tin.step';out.write_bytes(src.replace(old,new));return out

def display_to220(p,work):
    # Nominal fitted display state: shorten free tips, retaining their chamfers.
    # The distribution SHA is pinned in the lock. Only two distal Z coordinate
    # stations move together. Both bodies independently validated by OpenCascade.
    src=p.read_bytes();pat=rb"(CARTESIAN_POINT\('\s*',\([^,)]+,[^,)]+,)([^,)]+)(\)\))";changed=[]
    def cut(m):
        z=float(m[2]);
        if z>=-8:return m[0]
        changed.append(round(z,2));return m[1]+('%.6f'%(z+7.25)).encode()+m[3]
    data=re.sub(pat,cut,src);require(Counter(changed)=={-9.01:36,-9.75:18},'TO-220 free-tip stations changed');out=work/'TO-220-render-trim.step';out.write_bytes(data);return out

def fetch_model(url,p,want,fetch):
    if not p.exists() and fetch:
        tmp=p.with_suffix('.partial');subprocess.run(['curl','-fLsS','--retry','2','--max-time','90','-o',str(tmp),url],check=True)
        require(sha(tmp)==want,'remote model differs: '+url);tmp.replace(p)
    return p
# Require KiCad canonical text, fail rather than silently editing an unsupported syntax.
FOOT=re.compile(r'^\t\(footprint .*?^\t\)\n',re.M|re.S)
MODEL=re.compile(r'^\t\t\(model .*?^\t\t\)\n',re.M|re.S)

def run(board,bom,cm5,work,cache,lib,fetch=False):
    for p in (work,cache):require(not p.resolve().is_relative_to(ROOT),'private path inside repo: '+str(p));p.mkdir(parents=True,exist_ok=True)
    lockpath=lock_for(sha(board));lock=json.loads(lockpath.read_bytes());require(sha(bom)==lock['bom_sha256'],'BOM changed: re-audit fitted selections, then rebuild lock'); board=board.resolve();before=sha(board)
    b=K.LoadBoard(str(board));require(b.GetCopperLayerCount() in (6,8) and b.GetDesignSettings().GetBoardThickness()==1600000,'unexpected carrier layer count/thickness');from fabstack import native
    stack=native(board)
    # No opt-out, metadata token, borrowed report, archived Gerbers, or skip flag. Both six and eight
    # models use a NEW same-revision compilation for this run before applying any asset clauses.
    subprocess.run(['bash',str(ADAPT/'gate.sh'),str(board),str(work/'fresh-fab')],cwd=ROOT,check=True)
    proof=json.loads((work/'fresh-fab/gate.json').read_text());require(proof['board_sha256']==before and proof['stack']==stack['name'] and proof['copper_layers']==b.GetCopperLayerCount() and proof['pure_named_islands']==(321 if before==ECO else 322),'fresh CAM gate mismatch')
    fplist=list(b.GetFootprints());fps={f.GetReference():f for f in fplist};rows=csvrows(bom);fitted={r['ref']:r for r in rows if r['population']=='fit'};require(len(rows)==len({r['ref'] for r in rows}) and len(fps)==len(fplist),'duplicate ref');require(set(fps)=={r['ref'] for r in rows}|{'H1','H2','H3','H4','MODULE1'},'board/BOM references changed');require(set(fitted)|{'MODULE1'}==set(lock['placements']),'fitted/lock coverage differs');require(all(fps[h].GetAttributes()&K.FP_BOARD_ONLY and not any(p.GetNumber() for p in fps[h].Pads()) for h in ['H1','H2','H3','H4','MODULE1']),'unexpected electrical board-only');
    for r in rows:
        f=fps[r['ref']];require(f.GetFPIDAsString()==r['footprint'] and f.GetValue()==r['value'],r['ref']+' footprint/value changed');require(f.IsDNP()==(r['population']=='DNP') and f.GetFPIDAsString().startswith('TestPoint:')==(r['population']=='copper only'),r['ref']+' population changed')
    module=fps['MODULE1'];require(not module.IsDNP(),'MODULE1 may not be omitted');relative={}
    # Two socket axes have a sense (row 1 at +X, canonical). Validate both
    # centers AND row-1 direction in module frame, not just their separation.
    for r,lx in [('CN1',-.52),('CN2',33.48)]:
        f=fps[r];require(not f.IsDNP() and f.IsFlipped()==module.IsFlipped() and f.GetValue()=='10164227-1004A1RLF',r+' incorrect 4mm mate');center=world(module,(lx,21.5));pt1=world(f,(9.8,-1.54));expect1=world(module,(lx+1.54,31.3));ec=math.dist(center,vec(f.GetPosition()));ep=math.dist(expect1,pt1);require(ec<.04 and ep<.04,f'{r} does not mate: center/pin1 error {ec:.3f}/{ep:.3f}');relative[r]=[round(ec,4),round(ep,4)]
    txt=board.read_bytes().decode();require(len(FOOT.findall(txt))==len(fps),'unsupported footprint syntax');files={};poses={};summary=[];dests={};manifest={};
    for ref,rec in lock['placements'].items():
        f=fps[ref];require(pad_signature(f)==rec['pad_sha256'],ref+' canonical pad layout changed');asset=lock['assets'][rec['asset']];kind=asset['kind'];key=rec['asset'];
        if key not in files:
            p=(lib/asset['file'] if kind=='library' else HERE/'drawings'/asset['file'] if kind=='drawing' else cm5 if kind=='manufacturer' else fetch_model(asset['url'],cache/asset['file'],asset['sha256'],fetch));require(p.is_file() and sha(p)==asset['sha256'],f'{ref}: missing/changed {p}');files[key]=(cm5_display(p,work) if kind=='manufacturer' else display_to220(p,work) if key=='library:TO-220-3_Vertical' else display_vh(p,work) if key=='catalog:C160315' else p).resolve()
        require('envelope' not in files[key].name.lower(),'envelope not permitted');errs=registered(f,rec);pads=[p for p in f.Pads() if p.GetNumber()];wit=next((p for n in ['1','A1','A1B12','A1','11','K'] for p in pads if p.GetNumber()==n),pads[0] if pads else list(f.Pads())[0]);x,y=vec(f.GetPosition());wx,wy=vec(wit.GetPosition());side='bottom' if f.IsFlipped() else 'top'; poses[ref]=dict(side=side,xy=[x,y],degree=f.GetOrientationDegrees());rr=fitted.get(ref,{});summary.append(dict(ref=ref,mpn=rr.get('candidate_mpn','CM5R5 eMMC'),footprint=f.GetFPIDAsString(),side=side,x_mm=x,y_mm=y,angle_deg=f.GetOrientationDegrees(),pad=wit.GetNumber() or 'mount',pad_x_mm=wx,pad_y_mm=wy,asset=key,kind=kind,sha256=asset['sha256'],source=asset['source'],height_mm=rec['height_mm'],witness_max_mm=max(errs) if errs else '',limitations=rec['notes']));dests[ref]=(files[key],rec)
    for lifted in [False,True]:
        touched=set()
        def sub(m):
            t=m[0];ref=re.search(r'^\t\t\(property "Reference" "([^"\n]+)"',t,re.M).group(1);require(ref not in touched,ref);touched.add(ref);t=MODEL.sub('',t)
            if ref not in dests:return t
            p,r=dests[ref];require('"' not in str(p) and '\\' not in str(p),'unsafe model filename');off=list(r['offset']);
            if lifted and ref=='MODULE1':off[2]+=24
            def v(a):return ' '.join(f'{n:.8g}' for n in a)
            clause=f'\t\t(model "{p}"\n\t\t\t(offset (xyz {v(off)}))\n\t\t\t(scale (xyz {v(r["scale"])}))\n\t\t\t(rotate (xyz {v(r["rotate"])}))\n\t\t)\n';return t[:-3]+clause+'\t)\n'
        new=FOOT.sub(sub,txt);require(touched==set(fps) and MODEL.sub('',new)==MODEL.sub('',txt),'non-model text changed');name='lifted' if lifted else 'assembled';out=work/(name+'.kicad_pcb');require(out.resolve()!=board,'refuse overwrite input');out.write_bytes(new.encode());check=K.LoadBoard(str(out));require(all(len(f.Models())==(1 if f.GetReference() in dests else 0) for f in check.GetFootprints()),'roundtrip model coverage');manifest[name+'_sha256']=sha(out)
    summary.sort(key=lambda r:r['ref']);
    with (work/'per-ref.csv').open('w',newline='') as out:
        w=csv.DictWriter(out,list(summary[0]),lineterminator='\n');w.writeheader();w.writerows(summary)
    manifest.update(fab_gate_sha256=sha(work/'fresh-fab/gate.json'),fab_stack=stack['name'],copper_layers=b.GetCopperLayerCount(),board_sha256=before,bom_sha256=sha(bom),lock_sha256=sha(lockpath),model_stripped_pcb_sha256=hashlib.sha256(MODEL.sub('',txt).encode()).hexdigest(),overlay_edit='only model clauses differ (verified byte-for-byte after stripping)',fitted_bom=len(fitted),board_only_fitted=['MODULE1'],excluded={r['ref']:r['population'] for r in rows if r['population']!='fit'}|{r:'mount hole only' for r in ['H1','H2','H3','H4']},count=len(summary),classes=dict(Counter(r['kind'] for r in summary)),faces=dict(Counter(r['side'] for r in summary)),CM5_stack_mm=4,trimmed_to220_display_sha256=sha(work/'TO-220-render-trim.step'),tin_vh_display_sha256=sha(work/'JST-VH-display-tin.step'),cm5_display_sha256=sha(work/'CM5R5-display-soldermask.step'),cm5_display_change='one substrate COLOUR_RGB; no geometry, placement or other materials changed',lifted_diagnostic_extra_mm=24,socket_registration_center_pin1_error_mm=relative,unresolved=[],per_ref_sha256=sha(work/'per-ref.csv'));require(before==sha(board),'input changed');(work/'coverage.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps({k:manifest[k] for k in ['count','faces','classes','unresolved']}));return poses,b

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--board',type=Path,required=True);ap.add_argument('--bom',type=Path,required=True);ap.add_argument('--cm5',type=Path,required=True);ap.add_argument('--work',type=Path,required=True);ap.add_argument('--cache',type=Path,required=True);ap.add_argument('--lib',type=Path,default=Path(os.environ.get('KICAD10_3DMODEL_DIR','/usr/share/kicad/3dmodels')));ap.add_argument('--fetch',action='store_true');run(**vars(ap.parse_args()))

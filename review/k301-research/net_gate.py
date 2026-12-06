#!/usr/bin/env python3
"""Independent read-only transfer pin / float / native / named film-island checker.
--control checks the historical receipts; TE mode requires new joined-film evidence.
Does not check live contacts. Exit 1 rather than relaxing constraints.
"""
import argparse, csv, gzip, hashlib, io, json, math, subprocess
from collections import Counter
from pathlib import Path
import pcbnew as k

ROOT=Path(__file__).resolve().parents[2]
BASE='6556828'; BOARD=ROOT/'hardware/size25-six/tidyboard.kicad_pcb'; OLD_SHA='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a'
P='/battery/'
# Physical pin2 origin from TE p3; actual F-side placement is a mirrored bottom view, then rotated.
BOTTOM={'1':(7.5,-6.6),'2':(0.,0.),'3':(.5,-10.2),'4':(8.5,-10.2),'5':(.5,-7.2)}
NAMES={1:P+'COIL',2:'GND',3:P+'RUN',4:P+'HARNESS_FUSED_POS',5:P+'CHARGE_BAT'}
def must(condition,msg):
    if not condition:raise ValueError(msg)
def load_json(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:return json.load(f)
def git_blob(path):return subprocess.check_output(['git','-C',str(ROOT),'show',BASE+':'+path]);
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def get_json(directory,name):
    files=[f for f in [directory/(name+'.json'),directory/(name+'.json.gz')] if f.is_file()];must(len(files)==1,'ambiguous or missing '+name);return load_json(files[0])
def physical(points):
    # Accept rigid planar rotation (not reflection) AFTER the bottom→top flip. Compare absolute positions relative to #2.
    a=-7.5-6.6j; angle=(points['1']-points['2'])/a; must(abs(abs(angle)-1)<.002,'wrong scale / pin 1-2 distance');angle/=abs(angle)
    err=max(abs(points[n]-(points['2']+angle*complex(-x,y))) for n,(x,y) in BOTTOM.items());must(err<.04,'bottom-view orientation or pin pitch: max error %.3f mm'%err);return err

def film(component_rows,expected):
    cam={};seen=set()
    for c in component_rows:
        labs=c['labels'];must(len(labs)==1 and labs[0] not in seen,'short or split named copper '+str(labs));seen.add(labs[0])
        for pin in c['pins']:
            key=tuple(pin);must(key not in cam,'duplicate island pin '+str(key));cam[key]=labs[0]
    must(cam==expected,'CAM island/pin mismatch: '+str(list(set(cam.items())^set(expected.items()))[:8]));return len(seen)

def check(a):
    if a.control:must(sha(a.board)==OLD_SHA,'not historical board')
    else:must(sha(a.board)!=OLD_SHA,'unchanged historical board in TE mode')
    b=k.LoadBoard(str(a.board));fps={f.GetReference():f for f in b.GetFootprints()};must('F201' not in fps and b.GetCopperLayerCount()==6,'wrong revision/stack')
    must('K301' in fps and not fps['K301'].IsFlipped(),'top relay expected')
    old=Counter((r['ref'],r['pad'],r['net']) for r in csv.DictReader(io.StringIO(git_blob('review/harness-fuse/bom/lands.csv').decode())) if r['pad'] and r['net']);actual=Counter((ref,p.GetNumber(),p.GetNetname()) for ref,f in fps.items() for p in f.Pads() if p.GetNumber() and p.GetNetname());
    def others(co):return {key:n for key,n in co.items() if key[0]!='K301'}
    must(others(actual)==others(old),'non-relay pin count or net changed; independent review required')
    pins=list(fps['K301'].Pads()); coords={};bores={}
    if a.control:must(old==actual,'control pin count changed')
    else:
        f=fps['K301'];ident=f.GetValue()+' '+str(f.GetFPIDAsString());must('1393280-6' in ident or 'V23086' in ident, 'not a TE candidate identity')
        must(len(pins)==5 and len(set(a.ids))==5,'missing or duplicate TE land ID');byid={p.GetNumber():p for p in pins}
        for n,label in enumerate(a.ids,1):
            p=byid[label];s=str(n); pos=p.GetPosition();coords[s]=complex(pos.x/1e6,pos.y/1e6);d=p.GetDrillSize();dia=min(d.x,d.y)/1e6
            must(p.GetAttribute()==k.PAD_ATTRIB_PTH and dia>=(.88 if n in (1,2) else 1.35),'land has no safe nominal insertion allowance: '+s);bores[s]=dia
            if n>=3:must(p.GetNetname()==NAMES[n],'wrong throw net on physical pin '+s)
        must({byid[a.ids[0]].GetNetname(),byid[a.ids[1]].GetNetname()}=={NAMES[1],NAMES[2]},'wrong non-polar coil net pair');physical(coords)
    gate=get_json(a.proof,'gate');islands=get_json(a.proof,'partitions');must(gate['board_sha256']==sha(a.board),'stale board/film gate');must(gate['registered_plot_set']==islands['film_sha256'] and gate['copper_layers']==6 and gate['native_pcb_and_xml_pin_agreement'] is True,'unregistered or wrong plot set'); must(not islands['padless_or_mislabelled_routes'],'unexplained copper')
    for x in ['saved','refill']:
        drc=get_json(a.proof,x);must(not drc['violations'] and not drc['unconnected_items'] and not drc['schematic_parity'],'unclean '+x)
    if not a.control:must(a.films is not None,'must supply actual registered plot files')
    if a.films:
        for name,h in gate['registered_plot_set'].items():must(Path(name).name==name and sha(a.films/name)==h,'wrong film '+name)
    native={key[:2]:key[-1] for key in actual};num=film(islands['components'],native);must(num==gate['pure_named_islands'] and len(native)==gate['numbered_identities'],'inconsistent identity counts')
    return {'mode':'control' if a.control else 'TE catalog candidate','board_sha256':sha(a.board),'named_islands':num,'unique_pins':len(native),'registered_films':len(gate['registered_plot_set']),'actual_plot_hashes_rechecked':bool(a.films),'pads':[[p.GetNumber(),p.GetNetname(),p.GetPosition().x/1e6,p.GetPosition().y/1e6] for p in pins],'TE_finished_drill_nominals_mm':bores,'release':False}

def self_test():
    points={n:complex(-x,y)*1j+(90+42j) for n,(x,y) in BOTTOM.items()};physical(points)
    def reject(fn):
        try:fn()
        except ValueError:return
        raise AssertionError('invalid evidence passed')
    reject(lambda:physical({n:p.conjugate() for n,p in points.items()})); bad=points.copy();bad['3'],bad['5']=bad['5'],bad['3'];reject(lambda:physical(bad));
    expected={('K301','3'):'RUN',('K301','5'):'CHARGE'};correct=[{'labels':[v],'pins':[k]} for k,v in expected.items()];film(correct,expected)
    reject(lambda:film(correct[:1],expected));reject(lambda:film([{'labels':['RUN','CHARGE'],'pins':list(expected)}],expected));reject(lambda:film(correct+correct[:1],expected))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--board',type=Path,default=BOARD);ap.add_argument('--proof',type=Path,default=ROOT/'review/harness-fuse/proof');ap.add_argument('--films',type=Path);ap.add_argument('--control',action='store_true');ap.add_argument('--ids',nargs=5,default=list('12345'),help='native pad numbers in TE drawing pin order 1,2,3,4,5');ap.add_argument('--out',type=Path);args=ap.parse_args();self_test();d=json.dumps(check(args),indent=2)+'\n'
    if args.out:args.out.write_text(d)
    else:print(d,end='')

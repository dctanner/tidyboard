#!/usr/bin/env python3
"""Create a tiny standalone NON-PRODUCT 8-layer serial continuity fixture in NEW scratch.
Every inner conductor is necessary. Negative controls corrupt the last interior, outline and slot.
Run under same KiCad/CAM env as gate.sh. Never changes a product board or emits order data.
"""
import contextlib,io,sys,subprocess,csv,uuid,json,shutil
from pathlib import Path
from fabstack import names,recipe,files,native,one,require
from register import reg
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cam_audit
require(Path(cam_audit.__file__).parent==Path(__file__).resolve().parent,'loaded historical six-only auditor')

def fixture():
    def uid(x):return f'(uuid "{uuid.uuid5(uuid.NAMESPACE_DNS,"non-product-witness-"+str(x))}")'
    ns=names(8);ids=[0,4,6,8,10,12,14,2];active=' '.join(f'({i} "{n}" signal)' for i,n in zip(ids,ns));name,recipe8=recipe(8);stack=[]
    for i,(typ,mat,h) in enumerate(recipe8):
        if typ=='copper':stack.append(f'(layer "{ns[i//2]}" (type "copper") (thickness {h}))')
        else:stack.append(f'(layer "dielectric {1+i//2}" (type "{typ}") (thickness {h}) (material "{mat}") (epsilon_r {dict(FR4=4.6,**{"3313":4.1,"2116":4.16})[mat]}) (loss_tangent 0.02))')
    edges=[]
    pts=[(0,0),(40,0),(40,14),(0,14)]
    for i,((x,y),(u,v)) in enumerate(zip(pts,pts[1:]+pts[:1])):edges.append(f'(gr_line (start {x} {y}) (end {u} {v}) (stroke (width .05) (type default)) (layer "Edge.Cuts") {uid("edge"+str(i))})')
    geo=[]
    for i,n in enumerate(ns):
        x=3+4*i;geo.append(f'(segment (start {x} 5) (end {x+4} 5) (width .3) (layer "{n}") (net "GND") {uid("track"+str(i))})')
        if i:geo.append(f'(via (at {x} 5) (size .65) (drill .3) (layers "F.Cu" "B.Cu") (net "GND") {uid("via"+str(i))})')
    def land(ref,x,side):return f'(footprint "Test:Witness" (layer "{side}.Cu") (at {x} 5) {uid(ref)} (property "Reference" "{ref}" (at 0 0) (layer "{side}.SilkS") {uid(ref+"ref")} (effects (font (size 1 1)(thickness .15)))) (property "Value" "Witness" (at 0 1) (layer "{side}.Fab") {uid(ref+"val")} (effects (font (size 1 1)(thickness .15)))) (pad "1" smd rect (at 0 0) (size 1.3 1.3) (layers "{side}.Cu" "{side}.Paste" "{side}.Mask") (net "GND") {uid(ref+"pad")}))'
    hole=f'(footprint "Test:Locator" (layer "F.Cu") (at 5 10) {uid("hole")} (pad "" np_thru_hole oval (at 0 0) (size 2 1) (drill oval 2 1) (layers "*.Cu" "*.Mask") {uid("holepad")}))'
    other='(1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user) (5 "F.SilkS" user) (7 "B.SilkS" user) (25 "Edge.Cuts" user) (35 "F.Fab" user) (33 "B.Fab" user)'
    stack=['(layer "F.SilkS" (type "Top Silk Screen"))(layer "F.Paste" (type "Top Solder Paste"))(layer "F.Mask" (type "Top Solder Mask")(thickness .01524))',*stack,'(layer "B.Mask" (type "Bottom Solder Mask")(thickness .01524))(layer "B.Paste" (type "Bottom Solder Paste"))(layer "B.SilkS" (type "Bottom Silk Screen"))']
    return f'(kicad_pcb (version 20260206) (generator pcbnew) (generator_version "10.0") (general (thickness 1.6))(paper "A4") (layers {active} {other}) (setup (stackup {" ".join(stack)} (dielectric_constraints yes))) (property "FabStack" "{name}") {land("T1",3,"F")} {land("T2",35,"B")} {hole} {" ".join(edges+geo)})\n'

def exercise(w):
    require(not w.exists(),'specify NEW disk directory');w.mkdir(parents=True);board=w/'witness.kicad_pcb';board.write_text(fixture());pins=w/'pins.csv';pins.write_text('assembled_ref,pad,assembled_pcb_net\nT1,1,GND\nT2,1,GND\n');fs=w/'films';fs.mkdir();ls=','.join(native(board)['layers']+['F.Mask','B.Mask','F.Paste','B.Paste','F.Silkscreen','B.Silkscreen','Edge.Cuts']);subprocess.run(['kicad-cli','pcb','export','gerbers','--check-zones','-l',ls,'-o',str(fs),str(board)],check=True);subprocess.run(['kicad-cli','pcb','export','drill','--excellon-separate-th','-o',str(fs),str(board)],check=True)
    # Some clean KiCad projects use .gbr by default; product pipeline uses locked .kicad_pro and source plot options.
    outputs=reg(board,fs);require(outputs['stack']['name']=='JLC08161H-3313' and len(outputs['layer_report'])==8,'wrong nominal smoke stack');cam_audit.main(fs,pins);negative={}
    def bad(label,fn):
        try:fn()
        except (ValueError,AssertionError) as e:negative[label]=str(e)
        else:raise RuntimeError('MUTATION SURVIVED: '+label)
    def mutate(file,s,actions):
        old=file.read_bytes();file.write_text(s)
        try:
            for label,fn in actions:bad(label,fn)
        finally:file.write_bytes(old)
    inner=one(fs,'*.g6');text=inner.read_text(); # keep flashes/headers so layer-count/object-count tests alone would pass
    import re
    track=re.search(r'(%TO\.N,GND\*%\n(?:D\d+\*\n)?)(X27000000Y-5000000D02\*\nX31000000Y-5000000D01\*)',text);require(track,'missing L7 track witness');mutate(inner,text[:track.start(2)]+text[track.end(2):],[('fake-extra-layer-only-via-flashes',lambda:reg(board,fs)),('lost-L7-serial-continuity',lambda:cam_audit.main(fs,pins))]);
    mutate(inner,text.replace('X31000000Y-5000000D01*','X30000000Y-5000000D01*'),[('open-on-nonempty-L7-physical-partition',lambda:cam_audit.main(fs,pins))])
    p=one(fs,'*.gm1');s=p.read_text();require('X40000000' in s,'profile witness');mutate(p,s.replace('X40000000','X39000000'),[('valid-closed-but-wrong-profile',lambda:reg(board,fs))]);
    p=one(fs,'*-NPTH.drl');s=p.read_text();require('X4.5Y-10' in s and 'X5.5Y-10' in s,'slot witness');mutate(p,s.replace('X4.5Y-10.0','X5.0Y-9.5').replace('X5.5Y-10.0','X5.0Y-10.5'),[('rotated-slot-same-centre-and-tool',lambda:reg(board,fs))]);
    p=one(fs,'*-PTH.drl');s=p.read_text();mutate(p,s.replace('Plated,1,8,PTH','Plated,1,6,PTH'),[('false-through-span',lambda:files(fs,8))]);
    s=board.read_text();mutate(board,s.replace('JLC08161H-3313','generic-8'),[('unnamed-8-layer-stack',lambda:native(board))]);
    print(json.dumps(dict(nonproduct_diagnostic=True,eight_serial_sections=True,stack=outputs['stack'],negative_controls=negative),indent=2))
if __name__=='__main__':exercise(Path(sys.argv[1]).resolve())

#!/usr/bin/env python3
"""Write editable, embedded KiCad sheets + local libraries from the reviewed pin table."""
from circuit import *
from pathlib import Path
import uuid,json,os,subprocess,sys
root=Path(__file__).resolve().parent; os.chdir(root)
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/outputs/'+s))
def q(s):return json.dumps(str(s),ensure_ascii=False)
def f(n):return f'{n:.3f}'.rstrip('0').rstrip('.') or '0'
def ef(sz=1.0,hide=False):return f'(effects (font (size {sz} {sz}))'+(' (hide yes)' if hide else '')+')'
def prop(k,v,x,y,hide=False):return f'(property {q(k)} {q(v)} (at {f(x)} {f(y)} 0) {ef(1.05,hide)})'
stroke='(stroke (width 0.254) (type default))'
def line(a,b):return f'(polyline (pts (xy {f(a[0])} {f(a[1])}) (xy {f(b[0])} {f(b[1])})) {stroke} (fill (type none)))'
def rect(w,h):return f'(rectangle (start {f(-w)} {f(h)}) (end {f(w)} {f(-h)}) {stroke} (fill (type background)))'
def symbol(p,fullname):
    tag=p.ref.rstrip('0123456789'); n=len(p.pins); small=n<=2; w=2.54 if small else 10.16; ext=w+2.54; cnt=(n+1)//2; h=1.27 if small else cnt*1.27+1.27
    body=rect(w,h)
    if tag=='C':body=line((-.635,-1.27),(-.635,1.27))+line((.635,-1.27),(.635,1.27))+line((-w,0),(-.635,0))+line((w,0),(.635,0))
    if tag=='TP':body=f'(circle (center 0 0) (radius 0.635) {stroke} (fill (type none)))'+line((-w,0),(-.635,0))
    sym=f'(symbol {q(fullname)} (pin_names (offset 0.635)'+(' (hide yes)' if small else '')+') '+ ('(pin_numbers (hide yes)) ' if small else '')+f'(in_bom yes) (on_board yes) '+prop('Reference',tag,0,h+3.81)+prop('Value',p.value,0,h+1.9)+prop('Footprint',p.fp,0,0,True)
    name=fullname.split(':')[-1];sym+=f'(symbol {q(name+"_0_1")} {body}) (symbol {q(name+"_1_1")} '; pos=[]
    for i,(num,nm,net) in enumerate(p.pins):
        left=i<cnt; sign=-1 if left else 1; y=0 if small else (cnt-1)*1.27-2.54*(i%cnt);x=sign*ext; pos.append((x,-y,sign)); typ='passive'
        if tag=='U':
            if nm in ('VIN','IN1','IN2','AUX'):typ='power_in'
            elif nm in ('VOUT','VCC'):typ='power_out'
            elif nm=='OUT':typ='passive' # paired switch pads on the same die
            elif nm in ('EN','MODE','CHG','CHG_HI','FB','EXTVCC','ON','SYNC'):typ='input'
            elif nm in ('PG','nFAULT','CC','DEBUG','AUDIO','POL','UFP','LD_DET'):typ='open_collector'
        if tag=='TP' and net in (PACK,G) or tag=='TP' and net==V5 and p.ref=='TP553':typ='power_out'
        if tag=='F' and num=='2':typ='power_out' # fused downstream source
        sym+=f'(pin {typ} line (at {f(x)} {f(y)} {0 if left else 180}) (length 2.54) (name {q(nm)} {ef()}) (number {q(num)} {ef()}))'
    return sym+'))',pos,h
notes={'rail5':['PROTECTED 3S → 5.07 V common rail','8.5 A TOTAL incl. CM5, both 1.5 A USB hosts and accessories. CM5 contacts: HOLD. F500 is not pack protection. Positive-logic U500 runs with ON open.'], 'servo12':['PROTECTED 3S → regulated 12 V servo','2 A continuous target, 3 A brief. 400 kHz, 15 mΩ current sense. PG and CC status unused. Do not connect an actuator before regen testing.'], 'usbhosts':['Dual USB Type-C DFP | independent 1.5 A attach switches','USB 2.0 companions only. USB30_D = pins 134/136; USB31_D = 163/165. CM5_VBUS_EN = pin 111. No PD / SuperSpeed.']}
def capture(name):
    d=root/name;d.mkdir(exist_ok=True); rid=uid(name); symbols=[]; libs=[]; inst=[];link=[]
    parts=list(blocks[name].values());big=[p for p in parts if len(p.pins)>2]; small=[p for p in parts if len(p.pins)<=2]; 
    for p in parts:
        n=p.ref;lid='OutputSymbols:'+n; emb,pos,h=symbol(p,lid);symbols.append(emb);libs.append(symbol(p,n)[0]);
        if p in big:
            i=big.index(p);sx=60.96+(i%4)*91.44;sy=60.96+(i//4)*53.34
        else:
            i=small.index(p);sx=55.88+(i%4)*91.44;sy=(114.3 if len(big)<=4 else 155)+(i//4)*15.24
            sy=round(sy/1.27)*1.27
        a=uid(n); inst.append(f'(symbol (lib_id {q(lid)}) (at {f(sx)} {f(sy)} 0) (unit 1) (in_bom {"no" if n.startswith("TP") else "yes"}) (on_board yes) (uuid {a}) '+prop('Reference',n,sx,sy-h-4)+prop('Value',p.value,sx,sy-h-2)+prop('Footprint',p.fp,sx,sy,True)+f'(instances (project {q(name)} (path {q("/"+rid)} (reference {q(n)}) (unit 1)))))')
        for (pin,_,net),(x,y,sign) in zip(p.pins,pos):
            X=sx+x;Y=sy+y;edge=X+sign*2.54;k=n+'.'+pin
            if not net:link.append(f'(no_connect (at {f(X)} {f(Y)}) (uuid {uid(k+"nc")}))');continue
            link.append(f'(wire (pts (xy {f(X)} {f(Y)}) (xy {f(edge)} {f(Y)})) (stroke (width 0) (type default)) (uuid {uid(k+"w")}))')
            link.append(f'(global_label {q(net)} (shape passive) (at {f(edge)} {f(Y)} {180 if sign<0 else 0}) (effects (font (size 0.85 0.85)) (justify {"right" if sign<0 else "left"})) (uuid {uid(k+"l")}))')
    text=' '.join(f'(text {q(s)} (at 20.32 {18+i*5.08} 0) (effects (font (size {2 if i==0 else 1.27} {2 if i==0 else 1.27})) (justify left)) (uuid {uid(name+str(i))}))' for i,s in enumerate(notes[name]))
    (d/(name+'.kicad_sch')).write_text(f'(kicad_sch (version 20250114) (generator eeschema) (uuid {rid}) (paper "A3") (lib_symbols '+ '\n'.join(symbols)+')\n'+text+'\n'+'\n'.join(link+inst)+'\n(sheet_instances (path "/" (page "1"))))\n');(d/'OutputSymbols.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'+'\n'.join(libs)+')\n')
    (d/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "OutputSymbols")(type "KiCad")(uri "${KIPRJMOD}/OutputSymbols.kicad_sym")(options "")(descr "")))\n');(d/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "OutputParts")(type "KiCad")(uri "${KIPRJMOD}/../OutputParts.pretty")(options "")(descr ""))'+''.join(f' (lib (name "{lib}")(type "KiCad")(uri "${{KICAD10_FOOTPRINT_DIR}}/{lib}.pretty")(options "")(descr ""))' for lib in sorted({p.fp.split(':')[0] for p in parts}-{'OutputParts'}))+')\n')
    out=d/(name+'.kicad_pro');
    if not out.exists():out.write_text(json.dumps({'meta':{'filename':out.name,'version':1},'board':{'design_settings':{'rules':{'min_clearance':0.14,'min_track_width':0.15,'min_via_diameter':0.55,'min_through_hole_diameter':0.25},'defaults':{'zones':{'min_clearance':0.2}}}},'net_settings':{'meta':{'version':3},'classes':[{'name':'Default','clearance':0.15,'track_width':0.2,'via_diameter':0.6,'via_drill':0.3,'diff_pair_width':0.2,'diff_pair_gap':0.16}]}},indent=2)+'\n')
if __name__=='__main__':
    for name in sys.argv[1:] or blocks:capture(name)

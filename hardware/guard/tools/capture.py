#!/usr/bin/env python3
"""Native capture with embedded, typed symbols. All connectivity is editable in KiCad."""
from design import *
import json,re
q=lambda s:json.dumps(str(s),ensure_ascii=False)
fmt=lambda v:f'{v:.3f}'.rstrip('0').rstrip('.') or '0'
def at(x,y,rot=0):return f'(at {fmt(x)} {fmt(y)} {rot})'
def fx(size=1,hide=False):return f'(effects (font (size {size} {size}))'+(' (hide yes)' if hide else '')+')'
def prop(k,v,x,y,hide=False):return f'(property {q(k)} {q(v)} {at(x,y)} {fx(1.1,hide)})'
st='(stroke (width 0.22)(type default))(fill(type none))'
def line(*pts):return '(polyline (pts '+''.join(f'(xy {x} {y})' for x,y in pts)+')'+st+')'
def sym(p,lib):
    n=len(p.pins); sm=n<=2; w=2.54 if sm else 9.0; ext=5.08 if sm else 12.7; cnt=(n+1)//2; h=1.27 if sm else 1.27*cnt+1.27; tag=re.sub(r'\d+$','',p.ref)
    art=f'(rectangle (start {-w} {h})(end {w} {-h}) {st})'
    if tag=='C':art=line((-w,0),(-.45,0))+line((-.45,-1.4),(-.45,1.4))+line((.45,-1.4),(.45,1.4))+line((.45,0),(w,0))
    if tag=='D':art=line((-w,0),(-.8,0))+line((-.8,-1.25),(-.8,1.25))+line((-.8,0),(.85,1.25),(.85,-1.25),(-.8,0))+line((.85,0),(w,0))
    if tag=='SW':art=line((-w,0),(-1.3,0),(1.3,1.2))+line((1.3,0),(w,0))
    if tag=='TP':art=line((-w,0),(-.65,0))+f'(circle(center 0 0)(radius 0.65){st})'
    pos=[];pin=[]
    for i,(num,nm,n,typ) in enumerate(p.pins):
        l=i<cnt; s=-1 if l else 1; y=0 if sm else (cnt-1)*1.27-2.54*(i%cnt); x=ext*s;pos.append((x,-y,s));pin.append(f'(pin {typ} line {at(x,y,0 if l else 180)}(length {fmt(ext-w)})(name {q(nm)} {fx(.9)})(number {q(num)} {fx(.9)}))')
    s=f'(symbol {q(lib)} (pin_names(offset 0.5)'+(' (hide yes)' if sm and tag!='D' else '')+')'+ ('(pin_numbers(hide yes))' if sm else '')+'(in_bom yes)(on_board yes)'+prop('Reference',tag,0,h+4)+prop('Value',p.value,0,h+2)+prop('Footprint',p.fp,0,0,True)+f'(symbol "{p.ref}_0_1" {art})(symbol "{p.ref}_1_1" '+''.join(pin)+'))';return s,pos,h

def make():
    big=[p for p in parts.values() if len(p.pins)>2];small=[p for p in parts.values() if p not in big];emb=[];lib=[];links=[];inst=[];rid=uid('root')
    for p in parts.values():
        lid='GuardSymbols:'+p.ref;s,pos,h=sym(p,lid);emb.append(s);lib.append(sym(p,p.ref)[0]);i=(big if p in big else small).index(p);x=round((55+(i%5)*116)/1.27)*1.27;y=round(((50+45*(i//5)) if p in big else (167+23*(i//5)))/1.27)*1.27
        inst.append(f'(symbol(lib_id {q(lid)}) {at(x,y)}(unit 1)(in_bom {"no" if p.ref.startswith("TP") else "yes"})(on_board yes)(uuid {uid(p.ref)})'+prop('Reference',p.ref,x,y-h-4.6)+prop('Value',p.value,x,y-h-2.4)+prop('Footprint',p.fp,x,y,True)+f'(instances(project "guard"(path "/{rid}"(reference {q(p.ref)})(unit 1)))))')
        for (num,nm,n,typ),(dx,dy,sgn) in zip(p.pins,pos):
            X,Y=x+dx,y+dy;edge=X+sgn*2.54;k=p.ref+'.'+num
            if not n:links.append(f'(no_connect {at(X,Y)[:-3]})(uuid {uid(k+"nc")}))');continue
            links.append(f'(wire(pts(xy {fmt(X)} {fmt(Y)})(xy {fmt(edge)} {fmt(Y)}))(stroke(width 0)(type default))(uuid {uid(k+"wire")}))');links.append(f'(global_label {q(n)} (shape passive) {at(edge,Y,180 if sgn<0 else 0)} (effects(font(size .85 .85))(justify {"right" if sgn<0 else "left"}))(uuid {uid(k+"label")}))')
    title=lambda txt,x,y,size:f'(text {q(txt)} {at(x,y)}(effects(font(size {size} {size}))(justify left))(uuid {uid(txt)}))'
    notes=title('PROTECTED RUN AND SERVO GUARD  |  3S / Rev A engineering',17,17,2.5)+title('U902: hard UV + warning + shutdown timer. U903: manual arm; a recovered rail does not clock the latches. U905: latch-off motor breaker and reverse isolation.',17,24,1.3)+title('Joins, precision networks, timing, fault clamps and motor-side absorption. TP lands are copper integration points, not harness connectors.',17,150,1.3)
    (root/'guard.kicad_sch').write_text(f'(kicad_sch(version 20250114)(generator eeschema)(uuid {rid})(paper "A2")(lib_symbols '+ '\n'.join(emb)+')\n'+notes+'\n'+'\n'.join(links+inst)+'\n(sheet_instances(path "/"(page "1"))))\n')
    (root/'GuardSymbols.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)\n'+'\n'.join(lib)+')\n');(root/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "GuardSymbols")(type "KiCad")(uri "${KIPRJMOD}/GuardSymbols.kicad_sym")(options "")(descr "")))\n');(root/'fp-lib-table').write_text('(fp_lib_table (version 7)'+''.join(f' (lib (name "{l}")(type "KiCad")(uri "{u}")(options "")(descr ""))' for l in sorted({p.fp.split(':')[0] for p in parts.values()}) for u in [('${KIPRJMOD}/GuardParts.pretty' if l=='GuardParts' else '${KICAD10_FOOTPRINT_DIR}/'+l+'.pretty')])+')\n')
if __name__=='__main__':make()

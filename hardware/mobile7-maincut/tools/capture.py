#!/usr/bin/env python3
"""Native editable capture; reuse only symbol artwork from guard capture."""
from design import *
import importlib.util,json,csv
spec=importlib.util.spec_from_file_location('drawing',root.parent/'guard/tools/capture.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
q,at,prop,fmt=m.q,m.at,m.prop,m.fmt

def make():
    emb=[];lib=[];links=[];syms=[];rid=uid('sheet');small=0;big=0
    for p in parts.values():
        lid='CutParts:'+p.ref;s,pos,h=m.sym(p,lid);emb.append(s);lib.append(m.sym(p,p.ref)[0]);sm=len(p.pins)<=2
        if sm: x=48+112*(small%5);y=160+20*(small//5);small+=1
        else: x=49+115*(big%5);y=64+52*(big//5);big+=1
        x=round(x/1.27)*1.27;y=round(y/1.27)*1.27
        syms.append(f'(symbol(lib_id {q(lid)}) {at(x,y)}(unit 1)(in_bom {"no" if p.ref.startswith("TP") else "yes"})(on_board yes)(uuid {uid(p.ref)})'+prop('Reference',p.ref,x,y-h-4.6)+prop('Value',p.value,x,y-h-2.4)+prop('Footprint',p.fp,x,y,True)+prop('MPN',p.mpn,x,y,True)+f'(instances(project "maincut"(path "/{rid}"(reference {q(p.ref)})(unit 1)))))')
        for (num,_,n,_),(dx,dy,sgn) in zip(p.pins,pos):
            X,Y=x+dx,y+dy;edge=X+sgn*2.54;k=p.ref+'.'+num
            if not n:links.append(f'(no_connect (at {fmt(X)} {fmt(Y)})(uuid {uid(k+"nc")}))');continue
            links.append(f'(wire(pts(xy {fmt(X)} {fmt(Y)})(xy {fmt(edge)} {fmt(Y)}))(stroke(width 0)(type default))(uuid {uid(k+"w")}))');links.append(f'(global_label {q(n)} (shape passive) {at(edge,Y,180 if sgn<0 else 0)} (effects(font(size .85 .85))(justify {"right" if sgn<0 else "left"}))(uuid {uid(k+"l")}))')
    (root/'maincut.kicad_sch').write_text(f'(kicad_sch(version 20250114)(generator eeschema)(uuid {rid})(paper "A2")(lib_symbols '+ '\n'.join(emb)+')\n(text "MOBILE7 | positive RUN and 5 V sensing | independent grant and hard cut | inspection only" (at 22.86 20.32 0) (effects (font(size 2 2))(justify left))(uuid '+uid('title')+'))\n'+'\n'.join(links+syms)+'\n(sheet_instances(path "/"(page "1"))))\n');(root/'CutParts.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator kicad_symbol_editor)\n'+'\n'.join(lib)+')\n');(root/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "CutParts")(type "KiCad")(uri "${KIPRJMOD}/CutParts.kicad_sym")(options "")(descr "")))\n')
    with (root/'bom.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['ref','MPN','value','footprint']);w.writerows([p.ref,p.mpn,p.value,p.fp] for p in parts.values())
if __name__=='__main__': make()

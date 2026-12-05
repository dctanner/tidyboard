#!/usr/bin/env python3
"""Rebuild the native symbol library and schematic (no vendor CAD input)."""
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
from design import parts, symbols
root=Path(__file__).resolve().parents[1]
def uid(s):return str(uuid5(NAMESPACE_URL,'tidyboard/servo/'+s))
def m(v):return f'{float(v)*1.27:.4f}'.rstrip('0').rstrip('.') if v else '0'
def xy(x,y):return f'{m(x)} {m(y)}'
def at(x,y,d=0):return f'(at {xy(x,y)} {d})'
def fx(size=1.15,extra=''):return f'(effects (font (size {size} {size})) {extra})'
def prop(k,v,x,y,hide=False):return f'(property "{k}" "{v}" {at(x,y)} {fx(extra="(hide yes)" if hide else "")})'
st='(stroke (width 0.25) (type default))'; fill='(fill (type none))'
def box(x,y,a,b):return f'(rectangle (start {xy(x,y)}) (end {xy(a,b)}) {st} (fill (type background)))'
def line(*pts):return '(polyline (pts '+ ' '.join(f'(xy {xy(x,y)})' for x,y in pts)+f') {st} {fill})'
def diagram(n):
 if n=='R':return box(-4,1,4,-1)
 if n=='C':return ' '.join([line((-4,0),(-0.5,0)),line((0.5,0),(4,0)),line((-0.5,-2),(-0.5,2)),line((0.5,-2),(0.5,2))])
 if n=='Schottky':return ' '.join([line((-4,0),(-1.5,0)),line((-1.5,-2),(-1.5,2),(1.5,0),(-1.5,-2)),line((1,2),(1.5,2),(1.5,-2),(2,-2)),line((1.5,0),(4,0))])
 if n=='ESD':return ' '.join([line((-4,0),(-1.5,0)),line((-2,1.6),(-1.5,2),(-1.5,-2),(-1,-1.6)),line((1.5,2),(1.5,-2),(-1.5,0),(1.5,2)),line((1.5,0),(4,0))])
 if n.endswith('Land'):return f'(circle (center {xy(0,0)}) (radius 1.27) {st} {fill})'
 if n=='ServoPort':return box(-9,7,2,-7)
 return box(-10,6,10,-6)
def sym(n,embedded):
 pins=symbols[n]; tag=n if not embedded else 'Servo:'+n
 pref=next(r.rstrip('0123456789') for r,p in parts.items() if p[0]==n)
 simple=n in {'R','C','Schottky','ESD'} or n.endswith('Land')
 out=[f'(symbol "{tag}" (pin_numbers {"(hide yes)" if simple else ""}) (pin_names (offset 0.5) {"(hide yes)" if simple else ""}) (exclude_from_sim no) (in_bom {"no" if n.endswith("Land") else "yes"}) (on_board yes)',prop('Reference',pref,0,9),prop('Value',n,0,7),prop('Footprint','',0,0,True),f'(symbol "{n}_0_1" {diagram(n)})',f'(symbol "{n}_1_1"']
 for num,name,t,x,y,d in pins:out.append(f'(pin {t} line {at(x,y,d)} (length 2.54) (name "{name}" {fx(1.0)}) (number "{num}" {fx(0.95)}))')
 return '\n'.join(out)+'))'
lib=['(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)']+[sym(n,False) for n in symbols]+[')'];(root/'Servo.kicad_sym').write_text('\n'.join(lib)+'\n')
(root/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Servo")(type "KiCad")(uri "${KIPRJMOD}/Servo.kicad_sym")(options "")(descr "Original UART servo symbols")))\n')
rootid=uid('sheet');out=[f'(kicad_sch (version 20250114) (generator eeschema) (uuid {rootid}) (paper "A3") (title_block (title "Single-drop half-duplex UART servo") (rev "ENG-A"))','(lib_symbols',*[sym(n,True) for n in symbols],')']
def wire(x,y,a,b):out.append(f'(wire (pts (xy {xy(x,y)}) (xy {xy(a,b)})) (stroke (width 0) (type default)) (uuid {uid(f"wire{x},{y},{a},{b}")}))')
def label(n,x,y,d):out.append(f'(label "{n}" {at(x,y,d)} {fx(1.05, "(justify "+("left" if d==0 else "right")+" bottom)")} (uuid {uid(f"label{n}{x}{y}")}))')
# Closely related signal pins have continuous wires rather than disconnected stubs.
links=[('U800',4,'R801',1),('R801',2,'U801',2),('U802',1,'D800',2),('D800',1,'R802',1)]
linked={(r,p) for a,b,c,d in links for r,p in ((a,b),(c,d))}
def pinxy(ref,p):
 n,*_,x,y=parts[ref]; a,b=next(t[3:5] for t in symbols[n] if int(t[0])==p);return x+a,y-b
for r,(n,v,fp,nets,x,y) in parts.items():
 compact=n in {'R','C','Schottky','ESD'} or n.endswith('Land'); ry=5 if compact else 12
 out.extend([f'(symbol (lib_id "Servo:{n}") {at(x,y)} (unit 1) (exclude_from_sim no) (in_bom {"no" if n.endswith("Land") else "yes"}) (on_board yes) (dnp no) (uuid {uid(r)})',prop('Reference',r,x,y-ry),prop('Value',v,x,y-ry+2),prop('Footprint',fp,x,y,True),*[f'(pin "{p[0]}" (uuid {uid(r+p[0])}))' for p in symbols[n]],f'(instances (project "servo" (path "/{rootid}" (reference "{r}") (unit 1)))) )'])
 for pin,net in zip(symbols[n],nets):
  num=int(pin[0]);px,py=pinxy(r,num)
  if net is None or (r,num) in linked:continue
  direction=1 if pin[5]==180 else -1
  end=px+direction*16
  wire(px,py,end,py);label(net,end,py,180 if direction==1 else 0)
for a,b,c,d in links:
 x,y=pinxy(a,b);ex,ey=pinxy(c,d);assert y==ey;mid=(x+ex)//2;wire(x,y,mid,y);wire(mid,y,ex,y);label(parts[a][3][b-1],mid,y,0)
for x,y,t,size in [(15,14,'HOST / RAIL LANDS',1.8),(73,14,'01   UART to single-wire data   |   TX idle high = release; RX includes echo',1.8),(73,96,'02   Switched idle bias   |   diode isolates 5 V replies from bias supply',1.8),(228,138,'03   Keyed servo outlet',1.8),(12,177,'Engineering only. Interface lands join existing carrier nets; do not attach a second power source. See README for load, protocol and fault limits.',1.55)]:out.append(f'(text "{t}" {at(x,y)} {fx(size,"(justify left)")} (uuid {uid(t)}))')
out+=['(sheet_instances (path "/" (page "1")))',')'];(root/'servo.kicad_sch').write_text('\n'.join(out)+'\n')

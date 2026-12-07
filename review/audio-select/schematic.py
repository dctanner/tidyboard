"""Run from repo root with review/compact-bias/env.sh. Generates audio sheet, io and root only."""
from design import *
import sexpr as s,copy,os
from pathlib import Path
A=Path(project); base=A.parent/'lowz-select'; L=Path(os.environ['KICAD10_SYMBOL_DIR']);graphics=lambda sz='1.27':f'(effects (font (size {sz} {sz})))';suid=lambda n:f'(uuid "{uid(n)}")';cache={}; library={}; ents=[]
# Single functional drawing for the dual SC70 buffer; explicit TI DCK pins, no hidden power pins.
loc=s.parse('(symbol "ClockBuffer" (pin_names (offset 0.7)) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 7.62 0) (effects (font (size 1.27 1.27)))) (property "Value" "ClockBuffer" (at 0 -7.62 0) (effects (font (size 1.27 1.27)))) (symbol "ClockBuffer_1_1" (rectangle (start -6.35 6.35) (end 6.35 -6.35) (stroke (width 0.254) (type default)) (fill (type background)))))');unit=s.kid(loc,'symbol')
for num,n,typ,x,y,angle in [(1,'1A','input',-8.89,2.54,0),(2,'GND','power_in',0,-8.89,90),(3,'2A','input',-8.89,-2.54,0),(4,'2Y','output',8.89,-2.54,180),(5,'VCC','power_in',0,8.89,270),(6,'1Y','output',8.89,2.54,180)]:unit.append(s.parse(f'(pin {typ} line (at {x} {y} {angle}) (length 2.54) (name "{n}" {graphics()}) (number "{num}" {graphics()}))'))
library['AudioLocal']=['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor'],loc];s.save(A/'AudioLocal.kicad_sym',library['AudioLocal'])
def symbol(id):
 if id not in cache:
  lib,n=id.split(':'); library[lib]=library[lib] if lib in library else s.load(L/(lib+'.kicad_sym')); v=copy.deepcopy(next(k for k in s.kids(library[lib],'symbol') if s.val(k[1])==n));v[1]=s.q(id);cache[id]=v
 return cache[id]
for ref,p in parts.items():
 id=p['sym'];sym=symbol(id);x,y=p['schem'];x,y=round(round(x/1.27)*1.27,4),round(round(y/1.27)*1.27,4);pins=[n for n in s.walk(sym) if n[0]=='pin']; inst=['symbol',['lib_id',s.q(id)],['at',str(x),str(y),'0'],['unit','1'],['in_bom','yes'],['on_board','yes'],['dnp','yes' if p['dnp'] else 'no'],s.parse(suid(ref))];seen=set();xoff,yoff=(4,3) if ref.startswith(('R','C','FB')) else (0, -16 if ref.startswith('U1002') else -26 if ref=='U1000' else -10)
 for i,(k,v) in enumerate([('Reference',ref),('Value',p['val']),('Footprint',p['fp']),('MPN',p['mpn'])]):
  xx,yy=(x+xoff,y+yoff+2*i);ef=graphics('1.1') if xoff==0 else '(effects (font (size 1.1 1.1)) (justify left))';inst.append(s.parse(f'(property "{k}" "{v}" (at {xx:.3f} {yy:.3f} 0) {"(hide yes)" if i>=2 else ""} {ef})'))
 for pin in pins:
  num=s.val(s.kid(pin,'number')[1]);inst.append(s.parse(f'(pin "{num}" {suid(ref+":"+num)})'));px,py,ang=map(float,s.kid(pin,'at')[1:]); px,py=round(x+px,4),round(y-py,4);net=p['nets'][num];
  if (px,py) in seen:continue
  seen.add((px,py))
  if net is None:
   if pin[1]!='no_connect':ents.append(s.parse(f'(no_connect (at {px} {py}) {suid(ref+num+"nc")})'))
   continue
  dx,dy={0:(-5.08,0),90:(0,5.08),180:(5.08,0),270:(0,-5.08)}[ang];ex,ey=round(px+dx,4),round(py+dy,4);ents.append(s.parse(f'(wire (pts (xy {px} {py}) (xy {ex} {ey})) (stroke (width 0) (type default)) {suid(ref+num+"wire")})')); gl=net in external;rot=180 if dx<0 else 0;pos='right' if rot else 'left';ents.append(s.parse(f'({"global_label" if gl else "label"} "{net}" {"(shape passive)" if gl else ""} (at {ex} {ey} {rot}) (effects (font (size 1 1)) (justify {pos}{"" if gl else " bottom"})) {suid(ref+num+"label")})'))
 inst.append(s.parse(f'(instances (project "tidyboard" (path "/{rootid}/{sheetid}" (reference "{ref}") (unit 1))))'));ents.append(inst)
notes=[(25,20,'AUDIO   /   3.3 V   /   exclusive J105 or full-duplex PCM'),(25,95,'Default: R1000 open (SEL low), J105 has all four RP1 lines; audio isolated.'),(25,185,'Audio: fit R1000 only unpowered. Clock producer: GPIO18/19, RX20, TX21.'),(170,125,'Rear bottom-port mic: left slot; open NPTH exits FRONT, never tent/fill.'),(171,225,'GPIO17 low = mute; high = LEFT. BTL 8 ohm only, neither lead is ground.'),(171,234,'Reserve CM5 3V3 headroom; no USB load changes. Engineering hold.')];
for x,y,text in notes:ents.append(s.parse(f'(text "{text}" (at {x} {y} 0) (effects (font (size 1.4 1.4)) (justify left)) {suid(text)})'))
s.save(A/'audio.kicad_sch',['kicad_sch',['version','20260101'],['generator','eeschema'],['generator_version','"10.0"'],s.parse(suid('document')),['paper','"A2"'],['lib_symbols',*cache.values()],*ents]);root=s.load(base/'tidyboard.kicad_sch');sh=copy.deepcopy(s.kids(root,'sheet')[-1]);s.kid(sh,'at')[1:]=['25','165'];s.kid(sh,'uuid')[1]=s.q(sheetid);s.prop(sh,'Sheetname')[2]=s.q('Audio');s.kid(s.prop(sh,'Sheetname'),'at')[1:3]=['25','164'];s.prop(sh,'Sheetfile')[2]=s.q('audio.kicad_sch');s.kid(s.prop(sh,'Sheetfile'),'at')[1:3]=['25','189'];s.kid(s.kid(s.kid(s.kid(sh,'instances'),'project'),'path'),'page')[1]=s.q('11');root.append(sh);s.save(A/'tidyboard.kicad_sch',root)
io=s.load(base/'io.kicad_sch');seen=set()
for lb in s.kids(io,'global_label'):
 if s.val(lb[1]) in mov:seen.add(s.val(lb[1]));lb[1]=s.q(mov[s.val(lb[1])]);
assert seen==set(mov);s.save(A/'io.kicad_sch',io)
for table,keys in [('fp-lib-table',[(k,'Footprint') for k in ('Sensor_Audio','Inductor_SMD')]),('sym-lib-table',[(k,'Symbol') for k in library])]:
 t=s.load(base/table);names={s.val(s.kid(n,'name')[1]) for n in s.kids(t,'lib')}
 for k,kind in keys:
  if k not in names:
   uri=('${KICAD10_FOOTPRINT_DIR}/'+k+'.pretty' if kind=='Footprint' else ('${KIPRJMOD}/' if k=='AudioLocal' else '${KICAD10_SYMBOL_DIR}/')+k+'.kicad_sym');t.append(s.parse(f'(lib (name "{k}") (type "KiCad") (uri "{uri}") (options "") (descr "KiCad standard library"))'))
 s.save(A/table,t)

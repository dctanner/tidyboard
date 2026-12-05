"""Generate KiCad native schematic and original application-specific symbol library."""
from pathlib import Path
from uuid import UUID,uuid5
import json,os
from circuit import parts,defs
root=Path(__file__).resolve().parents[1]; os.chdir(root)
def uid(s):return str(uuid5(UUID('feb14ec8-98bf-4350-9eff-37f881235817'),s))
def q(s):return json.dumps(s,ensure_ascii=False)
def prop(name,v,x,y,hide=False):return f'(property {q(name)} {q(v)} (at {x:.4f} {y:.4f} 0) (effects (font (size 1.27 1.27)){" (hide yes)" if hide else ""}))'
stroke='(stroke (width 0.254) (type default))'; fill='(fill (type none))'
def poly(points):return '(polyline (pts '+''.join(f'(xy {x} {y})' for x,y in points)+f') {stroke} {fill})'
def rect(x,y,xx,yy):return f'(rectangle (start {x} {y}) (end {xx} {yy}) {stroke} (fill (type background)))'
spec={}; library=[]
for k,pins in defs.items():
    passive=k in ('R','L','C','Diode','LED','Fuse','TVS'); short=len(pins)<=5; h=1.27 if passive else 2.54*max(2,(len(pins)+1)//2)/2+1.27; w=2.54 if passive else 8.89; grid=2.54
    pinloc=[]; g='';
    if passive:
        pinloc=[(-5.08,0,0),(5.08,0,180)]
        if k in ('R','Fuse'):g=rect(-2.54,1.0,2.54,-1.0)+(poly([(-2.54,0),(2.54,0)]) if k=='Fuse' else '')
        if k=='C':g=poly([(-2.54,0),(-0.55,0)])+poly([(2.54,0),(.55,0)])+poly([(-.55,1.5),(-.55,-1.5)])+poly([(.55,1.5),(.55,-1.5)])
        if k in ('Diode','LED'):g=poly([(-2.54,0),(-1.1,0)])+poly([(-1.1,1.2),(-1.1,-1.2)])+poly([(-1.1,0),(1.1,1.2),(1.1,-1.2),(-1.1,0)])+poly([(1.1,0),(2.54,0)])
        if k=='TVS':g=poly([(-2.54,0),(-1.3,0)])+poly([(-1.3,1),(-1.3,-1),(0,0),(-1.3,1)])+poly([(0,.85),(0,-.85)])+poly([(1.3,1),(1.3,-1),(0,0),(1.3,1)])+poly([(1.3,0),(2.54,0)])
        if k=='L':g=''.join(f'(arc (start {(-2.54+i*1.27):.4f} 0) (mid {(-2.54+i*1.27+.635):.4f} .635) (end {(-2.54+(i+1)*1.27):.4f} 0) {stroke} {fill})' for i in range(4))
    else:
        # Two columns, pins on a 100-mil grid. Make every endpoint land on the 50-mil electrical grid.
        half=(len(pins)+1)//2; top=2.54*((half-1)//2); bottom=top-(half-1)*2.54; h=top+1.8;g=rect(-w,h,w,bottom-1.8)
        for i,p in enumerate(pins):pinloc.append((-(w+2.54) if i<half else w+2.54,top-(i%half)*2.54,0 if i<half else 180))
    sig=''.join(f'(pin {typ} line (at {x:.4f} {y:.4f} {a}) (length 2.54) (name {q(name)} (effects (font (size 1 1)))) (number {q(num)} (effects (font (size .9 .9)))))' for (num,name,typ),(x,y,a) in zip(pins,pinloc))
    base=f'(symbol "{k}" (pin_names (offset .4){" (hide yes)" if passive else ""}) '+('(pin_numbers (hide yes)) ' if passive else '')+'(exclude_from_sim no) (in_bom yes) (on_board yes) '+prop('Reference',{'R':'R','C':'C','L':'L','NMOS':'Q','Diode':'D','LED':'D','Fuse':'F','TVS':'D','Relay':'K'}.get(k,'U' if k.startswith(('BQ','LM')) else 'J'),0,h+3.8)+prop('Value',k,0,h+1.9)+f'(symbol "{k}_0_1" {g})(symbol "{k}_1_1" {sig}))'
    library.append(base);spec[k]=(pinloc,h)
# Explicit power source assertions for passive feeds only (the charger and regulator output pins retain their real types).
base='(symbol "POWER_FEED" (power) (pin_names (offset 0) (hide yes)) (pin_numbers (hide yes)) (exclude_from_sim no) (in_bom no) (on_board no) '+prop('Reference','#FLG',0,0,True)+prop('Value','POWER_FEED',0,2.54)+f'(symbol "POWER_FEED_0_1" {poly([(-.65,.65),(0,1.3),(.65,.65),(0,0),(-.65,.65)])})(symbol "POWER_FEED_1_1" (pin power_out line (at 0 0 90)(length 0)(name "~" (effects(font(size 1 1))))(number "1"(effects(font(size 1 1)))))))';library.append(base)
(root/'Battery.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator kicad_symbol_editor)\n'+'\n'.join(library)+'\n)\n');(root/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Battery")(type "KiCad")(uri "${KIPRJMOD}/Battery.kicad_sym")(options "")(descr "Original 3S power symbols")))\n')
sheet=uid('sheet'); out=[f'(kicad_sch (version 20250114) (generator eeschema) (uuid {sheet}) (paper "A1") (title_block (title "3S battery | protected discharge and isolated charge") (rev "A • engineering prototype")) (lib_symbols '+''.join(i.replace('(symbol "','(symbol "Battery:',1) for i in library)+')'];
def text(label,x,y,size=2):out.append(f'(text {q(label)} (at {x} {y} 0)(effects(font(size {size} {size}))(justify left))(uuid {uid(label)}))')
def netlabel(net,x,y,d,id):
    # Wire stub places label text outside the component, not over the symbol body.
    xx=x+d*3.81;out.append(f'(wire (pts(xy {x:.4f} {y:.4f})(xy {xx:.4f} {y:.4f}))(stroke(width 0)(type default))(uuid {uid(id+"w")}))');a=180 if d<0 else 0
    if net in ('GND','+PACK_PROTECTED'):
        out.append(f'(global_label {q(net)} (shape bidirectional) (at {xx:.4f} {y:.4f} {180 if d<0 else 0})(effects(font(size .95 .95))(justify {"right" if d<0 else "left"}))(uuid {uid(id+"l")}))')
    else:out.append(f'(label {q(net)} (at {xx:.4f} {y:.4f} {a})(effects(font(size 1 1))(justify {"right" if d<0 else "left"} bottom))(uuid {uid(id+"l")}))')
def inst(ref,k,val,fp,x,y,prh,virtual=False):
    out.append(f'(symbol (lib_id "Battery:{k}")(at {x:.4f} {y:.4f} 0)(unit 1)(exclude_from_sim no)(in_bom {"no" if virtual else "yes"})(on_board {"no" if virtual else "yes"})(dnp no)(uuid {uid(ref)})'+prop('Reference',ref,x,y-prh-4,virtual)+prop('Value',val,x,y-prh-2,virtual)+prop('Footprint',fp,x,y,True)+f'(instances(project "battery"(path "/{sheet}" (reference {q(ref)})(unit 1)))))')
# Functional panels. Components run in columns within each panel; numbering tracks PCB silkscreen.
order={1:['U101','J101','Q101','Q102','R101','C101','R102','R103','R104','C102','C103','R105','C104','C105','D101','R106','C106','R107','R108','C107','C108','C109','C110','C111','C112','R109','R110','R111','R112','R113','R114','R115','D102','L101','R116','C113','C114','C115','C116','R117','R118','R119','R120'],2:['U201','J201','J202','J203','F201','R201','Q201','Q202','R202','R203','R204','R205','R206','R207','R208','R209','R210','C201','C202','R211','R212','R213','R214','C203','C204','C205','C206','R215','R216','C207'],3:['K301','Q301','U301','J301','R301','D301','C301','C302','C303']};assert set(sum(order.values(),[]))==set(parts)
positions={};
for group,y0,heading in [(1,40,'01   DEDICATED DC CHARGER  /  15 V input • 12.60 V CC/CV • 2 A'),(2,218,'02   HARDWARE PROTECTOR  /  independent 3-cell OV, UV, current, temperature and balance'),(3,406,'03   RUN / CHARGE TRANSFER  /  no adapter-to-load path')]:
    text(heading,25,y0-14,3.2); off=0
    for j,ref in enumerate(order[group]):
        p=parts[ref];big_symbol=len(defs[p.kind])>10
        if big_symbol:xx=55; yy=y0+22
        else:
            i=j-(1 if group!=3 else 0);cols=8;xx=(149 if group!=3 else 55)+(i%cols)*84;yy=y0+12+(i//cols)*29
        x=round(xx/1.27)*1.27; y=round(yy/1.27)*1.27;positions[ref]=(x,y);pinloc,h=spec[p.kind];inst(ref,p.kind,p.value,p.fp,x,y,h)
        for (num,net),(dx,dy,ang) in zip(p.pins.items(),pinloc):
            px=x+dx;py=y-dy;id=ref+':'+num
            if net=='!':out.append(f'(no_connect (at {px:.4f} {py:.4f})(uuid {uid(id)}))')
            else:netlabel(net,px,py,-1 if ang==0 else 1,id)
text('Fused positives are live whenever the XT60 is attached. RAW_NEG is insulated from chassis, charge return and peripheral shields.',25,365)
text('J203: two electrically independent 103AT probes bonded to the same pack. Do not common their returns.',25,373)
text('Disconnect all loads before inserting the adapter. Open both pack plugs and remove adapter for service.',25,486)
text('External supply declarations (passive input / decoupled feeds):',25,511,1.8)
for j,net in enumerate(('GND','RAW_NEG','BMS_VDD','PVCC','AVCC')):
    ref=f'#FLG0{j+1}';x=(30+j*72)*1.27;y=420*1.27;inst(ref,'POWER_FEED','POWER_FEED','',x,y,0,True);netlabel(net,x,y,1,ref)
out.append('(sheet_instances (path "/" (page "1"))) (embedded_fonts no))');(root/'battery.kicad_sch').write_text('\n'.join(out)+'\n')

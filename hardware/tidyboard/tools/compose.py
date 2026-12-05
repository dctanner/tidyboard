#!/usr/bin/env python3
"""Compose immutable local routed source sections. Run using KiCad 10's Python."""
from pathlib import Path
import json,os,copy,uuid
from sexpr import *
import pcbnew as k
D=Path(__file__).resolve().parents[1]; H=D.parent; W=D/'.work'; W.mkdir(exist_ok=True)
modules={'carrier':H/'carrier','battery':H/'battery','rail5':H/'outputs/rail5','servo12':H/'outputs/servo12','usbhosts':H/'outputs/usbhosts','servo':H/'servo'}
# Transform x,y by rotation about (0,0), then translate, in mm.
placements={'carrier':(-82.116,-30.466,0),'usbhosts':(91,58,180),'rail5':(120,33,180),'servo12':(120,7,0),'servo':(-38,18,0),'battery':(59,3,0)}
# One stepped board. USB cables enter from north, HDMI from west. Leave open bay for guard.
outline=[(40,34),(86,34),(86,6),(200,6),(200,119),(40,119)]
net_equiv={'rail5':{'+PACK_PROTECTED':'+PACK_RUN','+5V_CM5':'+5V'},'servo12':{'+PACK_PROTECTED':'+PACK_RUN'},'usbhosts':{'+5V_CM5':'+5V','CM5_VBUS_EN':'VBUS_EN'},'servo':{'HOST_3V3':'+3V3','UART_SERVO_TX':'GPIO14','UART_SERVO_RX':'GPIO15','SERVO_12V_SW':'SERVO_12V_SW','GND':'GND'}}
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL,'tidyboard/integration/1/'+s))
def symid(n):return val(kid(n,'uuid')[1])
def file(m,ext):return modules[m]/(m+'.kicad_'+ext)
def rr(m,r):return {'battery':{'J101':'J401'},'servo12':{'C530':'C630','C531':'C631'}}.get(m,{}).get(r,r)

def passive_lands(syms):
    for a in kids(syms,'symbol'):
        if val(a[1]).split(':')[-1].startswith('TP'):
            for pin in walk(a):
                if pin[0]=='pin' and isinstance(pin[1],str):pin[1]='passive'
def mapped(m,n):
    if m=='carrier':return n
    bare=n.removeprefix('/')
    if bare in net_equiv.get(m,{}):return net_equiv[m][bare]
    if n.startswith('/'):return '/'+m+'/'+bare
    return n

def schematic():
    root=load(file('carrier','sch')); rootid=symid(root); sheets=[(s,val(prop(s,'Sheetfile')[2])) for s in kids(root,'sheet')]; root[:]=[a for a in root if a not in [s for s,_ in sheets]]
    for t in list(root):
        if isinstance(t,list) and t[0] in ('text','title_block'):root.remove(t)
    def adjust(x):
        for a in walk(x):
            if a[0]=='project':a[1]=q('tidyboard')
    def sheet(name,filename,ident,index):
        x=25+(index%3)*82;y=43+(index//3)*42
        return parse(f'(sheet (at {x} {y})(size 61 23)(stroke(width 0)(type default))(fill(color 0 0 0 0))(uuid "{ident}")(property "Sheetname" "{name}"(at {x} {y-1} 0)(effects(font(size 1.6 1.6))(justify left bottom)))(property "Sheetfile" "{filename}"(at {x} {y+24} 0)(effects(font(size 1.2 1.2))(justify left top)))(instances(project "tidyboard"(path "/{rootid}"(page "{index+2}")))))')
    idx=0
    for s,filename in sheets:
        if filename in ('usb-integration.kicad_sch','power-integration.kicad_sch'):continue
        sch=load(modules['carrier']/filename);adjust(sch);save(D/filename,sch);root.append(sheet(val(prop(s,'Sheetname')[2]),filename,symid(s),idx));idx+=1
    for m,src in list(modules.items())[1:]:
        sch=load(file(m,'sch'));sid=uid('sheet:'+m);root.append(sheet(m,m+'.kicad_sch',sid,idx));idx+=1;adjust(sch)
        for a in walk(sch):
            if a[0]=='path' and val(a[1]).startswith('/'+symid(sch)):a[1]=q('/'+rootid+'/'+sid)
            if a[0]=='reference':a[1]=q(rr(m,val(a[1])))
            if a[0]=='property' and a[1]==q('Reference'):a[2]=q(rr(m,val(a[2])))
            if a[0] in ('lib_id','symbol') and isinstance(a[1],str) and a[1].startswith('"OutputSymbols:'):a[1]=a[1].replace('OutputSymbols:',m+':')
        if m in ('rail5','servo12','usbhosts'):
            passive_lands(kid(sch,'lib_symbols'));lib=load(src/'OutputSymbols.kicad_sym');passive_lands(lib);save(D/(m+'.kicad_sym'),lib)
        for a in sch[:]: 
            if not isinstance(a,list):continue
            if a[0]=='sheet_instances':sch.remove(a);continue
            if a[0] in ('label','global_label') and val(a[1]) in net_equiv.get(m,{}):
                a[1]=q(net_equiv[m][val(a[1])]);
                if a[0]=='label':a[0]='global_label';a.insert(2,['shape','bidirectional'])
            if a[0]=='symbol' and m=='battery' and val(prop(a,'Reference')[2])=='J301':kid(a,'dnp')[1]='yes'
            if a[0]=='symbol' and m=='servo' and val(kid(a,'lib_id')[1]) in ('Servo:HostTxLand','Servo:PowerLand'):
                kid(a,'lib_id')[1]=q('Servo:Land') # actual upstream drivers in parent
        for a in walk(sch):
            if a[0]=='uuid':a[1]=q(uid(m+':sch:'+val(a[1])))
        save(D/(m+'.kicad_sch'),sch)
    root.append(parse(f'(text "TIDYBOARD  /  integrated engineering draft\\nGuard not populated: battery and motor feeds isolated. See README before editing." (at 25 20 0)(effects(font(size 2 2))(justify left))(uuid "{uid("title")}"))'));save(D/'tidyboard.kicad_sch',root)
    for table in ('sym-lib-table','fp-lib-table'):
        libs={}
        for m,src in modules.items():
            t=load(src/table)
            for lib in kids(t,'lib'):
                name=kid(lib,'name');uri=kid(lib,'uri');name[1]=q(m) if name[1]==q('OutputSymbols') else name[1];uri[1]=uri[1].replace('${KIPRJMOD}/','${KIPRJMOD}/'+os.path.relpath(src,D)+'/');
                if table=='sym-lib-table' and val(name[1])==m:uri[1]=q('${KIPRJMOD}/'+m+'.kicad_sym')
                libs.setdefault(name[1],lib)
        save(D/table,[t[0],['version','7'],*libs.values()])
    pro=json.loads(file('carrier','pro').read_text());pro['meta']['filename']='tidyboard.kicad_pro';pro['sheets']=[[rootid,'Root']]+[[symid(s),val(prop(s,'Sheetname')[2])] for s in kids(root,'sheet')];(D/'tidyboard.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n')

def board():
    parts=[];base=None;seen=set()
    for m,src in modules.items():
        b=k.LoadBoard(str(file(m,'pcb')));dx,dy,rot=placements[m];offset=k.VECTOR2I(k.FromMM(dx),k.FromMM(dy))
        if m=='battery':b.FindFootprintByReference('J301').SetDNP(True) # replaced by internal pre-guard join, not a second DC outlet
        for i in [*b.GetFootprints(),*b.GetDrawings(),*b.GetTracks(),*b.Zones()]:
            if rot:i.Rotate(k.VECTOR2I(0,0),k.EDA_ANGLE(rot,k.DEGREES_T))
            i.Move(offset)
        tmp=W/(m+'.kicad_pcb');k.SaveBoard(str(tmp),b);doc=load(tmp)
        if m=='carrier':base=[v for v in doc if not isinstance(v,list) or v[0] in ('version','generator','generator_version','general','paper','layers','setup','embedded_fonts')]
        for a in doc[1:]:
            if a[0] not in ('footprint','segment','arc','via','zone','gr_line','gr_arc','gr_rect','gr_text','gr_poly','gr_circle'):continue
            if a[0].startswith('gr_'):
                if kid(a,'layer')[1]!=q('Dwgs.User') or m!='carrier':continue # strip old standalone mask openings/logos, esp. across former edge
            if a[0]=='via' and a[1]=='buried' and kid(a,'layers')[1:]==[q('F.Cu'),q('B.Cu')]:a.pop(1)
            if a[0]=='zone':
                a[:]=[v for v in a if not isinstance(v,list) or v[0] not in ('filled_polygon','fill_segments','filled_areas_thickness')];ly=kid(a,'layer')[1];n=val(kid(a,'net')[1]);
                if m=='carrier': # Old overhanging planes were cropped by the old frame. Constrain them explicitly.
                    xy=[(40,58),(95,58),(95,98),(40,98)];kid(kid(a,'polygon'),'pts')[1:]=[['xy',str(x),str(y)] for x,y in xy]
                if n=='GND' and ly in (q('In1.Cu'),q('In4.Cu')) and m!='battery':continue
            if a[0]=='footprint' and m!='carrier':
                r=prop(a,'Reference');r[2]=q(rr(m,val(r[2])));
                for pth in kids(a,'path'):pth[1]=q('/'+uid('sheet:'+m)+'/'+uid(m+':sch:'+val(pth[1]).split('/')[-1]))
                if kids(a,'path'):
                    a[:]=[v for v in a if not isinstance(v,list) or v[0] not in ('sheetname','sheetfile')];a.extend([['sheetname',q(m)],['sheetfile',q(m+'.kicad_sch')]])
            for v in walk(a):
                if v[0]=='net':v[1]=q(mapped(m,val(v[1])))
                if v[0] in ('layer','layers') and m!='carrier':
                    lm={'In1.Cu':'In2.Cu','In2.Cu':'In3.Cu'} if m=='battery' else {'In2.Cu':'In3.Cu'}
                    for j in range(1,len(v)):
                        if isinstance(v[j],str) and val(v[j]) in lm:v[j]=q(lm[val(v[j])])
            for v in walk(a):
                if v[0]!='uuid':continue
                old=val(v[1]);tag=old
                if tag in seen:
                    ctx=prop(a,'Reference')[2] if a[0]=='footprint' else str(len(parts));tag=uid(m+':pcb:'+ctx+':'+old);assert tag not in seen;v[1]=q(tag)
                seen.add(tag)
            parts.append(a)
    setup=kid(base,'setup');setup[:]=[v for v in setup if not isinstance(v,list) or v[0]!='stackup']
    stack=['stackup'];outer=kid(kid(load(file('battery','pcb')),'setup'),'stackup');stack+=kids(outer,'layer')[:3]
    for i,layer in enumerate(('F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu')):
        stack.append(parse(f'(layer "{layer}" (type "copper") (thickness {0.07 if i in (0,5) else 0.035}))'))
        if i<5:
            thickness=(.105,.19,.73,.19,.105)[i];kind='prepreg' if i%2==0 else 'core'
            stack.append(parse(f'(layer "dielectric {i+1}" (type "{kind}") (thickness {thickness})(material "FR4")(epsilon_r 4.5)(loss_tangent 0.02))'))
    stack+=kids(outer,'layer')[-3:]+kids(outer,'copper_finish')+kids(outer,'dielectric_constraints');setup.insert(1,stack)
    for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):parts.append(parse(f'(gr_line(start {a[0]} {a[1]})(end {b[0]} {b[1]})(stroke(width 0.05)(type solid))(layer "Edge.Cuts")(uuid "{uid("edge:"+str(i))}"))'))
    # Wide L4 distribution neck joins existing local 5 V islands, without crossing battery input or the unsafe side of either guard.
    bridge=[(88.7,28),(98,28),(98,34),(91,41),(91,62),(64,62),(64,54),(85,54),(85,36),(88.7,32.3)]
    parts.append(parse(f'(zone(net "+5V")(layer "In3.Cu")(priority 50)(uuid "{uid("5vbridge")}")(hatch edge 0.5)(connect_pads yes(clearance 0.22))(min_thickness 0.18)(fill yes(thermal_gap 0.3)(thermal_bridge_width 0.35))(polygon(pts '+''.join(f'(xy {x} {y})' for x,y in bridge)+')))'))
    for layer in ('In1.Cu','In4.Cu'):
        # Wrap the entire board; clearances around all non-GND pads/vias are applied by the native filler.
        parts.append(parse(f'(zone(net "GND")(layer "{layer}")(uuid "{uid(layer)}")(hatch edge 0.5)(connect_pads yes(clearance 0.22))(min_thickness 0.18)(fill yes(thermal_gap 0.3)(thermal_bridge_width 0.35))(polygon(pts '+''.join(f'(xy {x} {y})' for x,y in outline)+')))'))
    p=D/'tidyboard.kicad_pcb';save(p,base+parts);b=k.LoadBoard(str(p));from routes import join;join(b);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(p),b),'Cannot save filled/routed PCB'
if __name__=='__main__':schematic();board()

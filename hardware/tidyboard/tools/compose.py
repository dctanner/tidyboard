#!/usr/bin/env python3
"""Compose immutable local routed source sections. Run using KiCad 10's Python."""
from pathlib import Path
import json,os,copy,uuid
from sexpr import *
import pcbnew as k
D=Path(__file__).resolve().parents[1]; H=D.parent; W=D/'.work'; W.mkdir(exist_ok=True)
modules={'carrier':H/'carrier','battery':H/'battery','rail5':H/'outputs/rail5','servo12':H/'outputs/servo12','usb-argo':H/'usb-argo','servo':H/'servo','guard':H/'guard'}
# Transform x,y by rotation about (0,0), then translate, in mm.
# Fixed carrier RF/USB artwork; clockwise KiCad board axes are y-down.
from compact_placement import placements,flipped,outline,bridge
net_equiv={'guard':{'PACK_RUN':'+PACK_RUN','POWER_LOW_N':'GPIO23','SERVO_ENABLE':'GPIO22','HOST_3V3':'+3V3'},'rail5':{'+PACK_PROTECTED':'+PACK_RUN','+5V_CM5':'+5V'},'servo12':{'+PACK_PROTECTED':'+PACK_RUN'},'usbhosts':{'+5V_CM5':'+5V','CM5_VBUS_EN':'VBUS_EN'},'servo':{'HOST_3V3':'+3V3','UART_SERVO_TX':'GPIO14','UART_SERVO_RX':'GPIO15','SERVO_12V_SW':'SERVO_12V_SW','GND':'GND'}}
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
    # Explicit source-role variants on the actual conducting components, not TP source flags.
    # CN1.43 remains passive: both physical 3V3 supply contacts are one CM5 source.
    integrated=['kicad_symbol_lib',['version','20241209'],['generator','kicad_symbol_editor']]
    def supply(sch,ref,num):
        inst=next(a for a in kids(sch,'symbol') if prop(a,'Reference')[2]==q(ref));libid=kid(inst,'lib_id');symbols=kid(sch,'lib_symbols');orig=next(a for a in kids(symbols,'symbol') if a[1]==libid[1]);a=copy.deepcopy(orig);name=val(orig[1]).split(':')[-1];new='Source_'+ref;a[1]=libid[1]=q('AssembledPower:'+new)
        for u in kids(a,'symbol'):u[1]=q(new+val(u[1])[len(name):]);
        pin=next(p for p in walk(a) if p[0]=='pin' and kid(p,'number')[1]==q(num));pin[1]='power_out';symbols.append(a);lib=copy.deepcopy(a);lib[1]=q(new);integrated.append(lib)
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
        if m=='usb-argo':
            # Remove the 11-pin stand-in and only the wires/labels at its terminal positions.
            datum=next(s for s in kids(sch,'symbol') if prop(s,'Reference')[2]==q('J699'));sch.remove(datum)
            for a in list(sch):
                if not isinstance(a,list) or a[0] not in ('global_label','wire'):continue
                xy=kid(a,'at') if a[0]=='global_label' else kids(kid(a,'pts'),'xy')[0]
                if 136<float(xy[1])<169 and 107<float(xy[2])<122:sch.remove(a)
            usb_lib=load(src/'argo-v2-easyedapro.kicad_sym')
            for v in walk(usb_lib):
                if v[0]=='property' and v[1]==q('Footprint'):v[2]=v[2].replace('argo-v2-easyedapro:','usb-argo-lib:')
            save(D/'usb-argo-lib.kicad_sym',usb_lib)
            for sh in kids(sch,'sheet'):
                filename=val(prop(sh,'Sheetfile')[2]);sub=load(src/filename);adjust(sub)
                for v in walk(sub):
                    if v[0]=='path':v[1]=q('/'+rootid+'/'+sid+val(v[1]).removeprefix('/'+symid(sch)))
                    if v[0] in ('symbol','lib_id') and isinstance(v[1],str):v[1]=v[1].replace('argo-v2-easyedapro:','usb-argo-lib:')
                    if v[0]=='property' and v[1]==q('Footprint'):v[2]=v[2].replace('argo-v2-easyedapro:','usb-argo-lib:')
                save(D/filename,sub)
        if m in ('rail5','servo12','usb-argo'):
            passive_lands(kid(sch,'lib_symbols'));lib=load(src/'OutputSymbols.kicad_sym');passive_lands(lib);save(D/(m+'.kicad_sym'),lib)
        if m=='guard':
            def roles(s):
                passive_lands(s)
                for a in kids(s,'symbol'):
                    if val(a[1]).split(':')[-1]=='Q900':
                        for pin in walk(a):
                            if pin[0]=='pin' and kid(pin,'number')[1]==q('2'):pin[1]='power_out' # switched PMOS drain, never the incoming source
            roles(kid(sch,'lib_symbols'));lib=load(src/'GuardSymbols.kicad_sym');roles(lib);save(D/'GuardSymbols.kicad_sym',lib)
        for a in sch[:]: 
            if not isinstance(a,list):continue
            if a[0]=='sheet_instances':sch.remove(a);continue
            if a[0] in ('label','global_label') and val(a[1]) in net_equiv.get(m,{}):
                a[1]=q(net_equiv[m][val(a[1])]);
                if a[0]=='label':a[0]='global_label';a.insert(2,['shape','bidirectional'])
            if a[0]=='symbol' and m=='battery' and val(prop(a,'Reference')[2])=='J301':kid(a,'dnp')[1]='yes'
            if a[0]=='symbol' and m=='servo' and val(kid(a,'lib_id')[1]) in ('Servo:HostTxLand','Servo:PowerLand'):
                kid(a,'lib_id')[1]=q('Servo:Land') # actual upstream drivers in parent
        if m=='battery':supply(sch,'Q301','2')
        if m=='servo12':supply(sch,'R510','2')
        for a in walk(sch):
            if a[0]=='uuid' and m!='usb-argo':a[1]=q(uid(m+':sch:'+val(a[1])))
        save(D/(m+'.kicad_sch'),sch)
    root.append(parse(f'(text "TIDYBOARD  /  integrated engineering draft\\nGuarded 3S pack / eMMC CM5 / two USB2 hosts / switched serial servo. Engineering validation only." (at 25 20 0)(effects(font(size 2 2))(justify left))(uuid "{uid("title")}"))'));save(D/'tidyboard.kicad_sch',root)
    save(D/'AssembledPower.kicad_sym',integrated)
    for table in ('sym-lib-table','fp-lib-table'):
        libs={}
        for m,src in modules.items():
            t=load(src/table)
            for lib in kids(t,'lib'):
                name=kid(lib,'name');uri=kid(lib,'uri');name[1]=q(m) if name[1]==q('OutputSymbols') else name[1];uri[1]=uri[1].replace('${KIPRJMOD}/','${KIPRJMOD}/'+os.path.relpath(src,D)+'/');
                if table=='sym-lib-table' and val(name[1])==m:uri[1]=q('${KIPRJMOD}/'+m+'.kicad_sym')
                if table=='sym-lib-table' and name[1]==q('GuardSymbols'):uri[1]=q('${KIPRJMOD}/GuardSymbols.kicad_sym')
                if m=='usb-argo' and name[1]==q('argo-v2-easyedapro'):
                    name[1]=q('usb-argo-lib')
                    if table=='sym-lib-table':uri[1]=q('${KIPRJMOD}/usb-argo-lib.kicad_sym')
                libs.setdefault(name[1],lib)
        if table=='sym-lib-table':libs['AssembledPower']=parse('(lib(name "AssembledPower")(type "KiCad")(uri "${KIPRJMOD}/AssembledPower.kicad_sym")(options "")(descr "Physical board supply roles"))')
        save(D/table,[t[0],['version','7'],*libs.values()])
    pro=json.loads(file('carrier','pro').read_text());pro['board']['design_settings']['rules'].update(min_hole_clearance=.18,min_through_hole_diameter=.25,min_via_annular_width=.1);pro['meta']['filename']='tidyboard.kicad_pro';pro['sheets']=[[rootid,'Root']]+[[symid(s),val(prop(s,'Sheetname')[2])] for s in kids(root,'sheet')];(D/'tidyboard.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n')

def board():
    parts=[];base=None;seen=set()
    for m,src in modules.items():
        b=k.LoadBoard(str(file(m,'pcb')));dx,dy,rot=placements[m];offset=k.VECTOR2I(k.FromMM(dx),k.FromMM(dy))
        if m=='battery':b.FindFootprintByReference('J301').SetDNP(True) # replaced by internal pre-guard join, not a second DC outlet
        for i in [*b.GetFootprints(),*b.GetDrawings(),*b.GetTracks(),*b.Zones()]:
            if m in flipped:i.Flip(k.VECTOR2I(0,0),k.FLIP_DIRECTION_LEFT_RIGHT)
            if rot:i.Rotate(k.VECTOR2I(0,0),k.EDA_ANGLE(rot,k.DEGREES_T))
            i.Move(offset)
        from power_reland import reland
        cut=reland(m,b)
        tmp=W/(m+'.kicad_pcb');k.SaveBoard(str(tmp),b);doc=load(tmp)
        if m=='carrier':base=[v for v in doc if not isinstance(v,list) or v[0] in ('version','generator','generator_version','general','paper','layers','setup','embedded_fonts')]
        usbids={val(x) for g in kids(doc,'group') if val(g[1])!='DATUM-DO-NOT-COPY' for x in kid(g,'members')[1:]}
        for a in doc[1:]:
            if a[0] in ('segment','via','arc') and symid(a) in cut:continue
            if a[0]=='group':
                if m!='usb-argo' or val(a[1])!='DATUM-DO-NOT-COPY':parts.append(a)
                continue
            if m=='usb-argo' and (not kids(a,'uuid') or symid(a) not in usbids):continue
            if m=='usb-argo' and a[0] in ('segment','via','arc'):
                net=val(kid(a,'net')[1]);pts=[kid(a,'at')] if a[0]=='via' else [kid(a,'start'),kid(a,'end')]
                if net in ('SS_ATT_N','SS_VBUS_GATE') or (net=='VBUS_EN' and max(float(p[2]) for p in pts)>86.01) or (net=='+3V3' and min(float(p[2]) for p in pts)<96.6):continue
            if m=='usb-argo' and a[0]=='via' and kid(a,'at')[1:] in (['159.52','96'],['154.0625','112.65'],['154.91','104.7'],['162.457','103.3425'],['161.2745','108.274']):continue
            if m=='carrier' and a[0]=='footprint' and prop(a,'Reference')[2]==q('J102'):kid(a,'at')[1:3]=['169','84']
            if m=='carrier' and a[0] in ('segment','arc') and symid(a) in ('f25469e4-9a10-4257-9f12-3133b11e28fc','3cf52082-ec1b-4312-b0ad-912e90e1260e','c4fbd340-137a-455a-8a3d-3411a0bfc339'):continue
            if m=='carrier' and a[0]=='via' and symid(a)=='dbc9d6f2-78a7-457c-be60-0fb71cb8e2bd':kid(a,'at')[1:]=['160.10','103.3']
            if m=='carrier' and a[0]=='via' and symid(a)=='76e58cff-0ec9-4c23-883c-980d59031783':kid(a,'at')[1:]=['155.72','93.95']
            if m=='carrier' and a[0]=='segment' and symid(a)=='f25469e4-9a10-4257-9f12-3133b11e28fc':kid(a,'end')[1:]=['155.72','93.95']
            if a[0] not in ('footprint','segment','arc','via','zone','gr_line','gr_arc','gr_rect','gr_text','gr_poly','gr_circle'):continue
            if a[0].startswith('gr_'):
                if kid(a,'layer')[1]!=q('Dwgs.User') or m!='carrier':continue # strip old standalone mask openings/logos, esp. across former edge
            if a[0]=='via' and a[1]=='buried' and kid(a,'layers')[1:]==[q('F.Cu'),q('B.Cu')]:a.pop(1)
            if a[0]=='zone':
                a[:]=[v for v in a if not isinstance(v,list) or v[0] not in ('filled_polygon','fill_segments','filled_areas_thickness')];ly=kid(a,'layer')[1];n=val(kid(a,'net')[1]);
                if m=='carrier': # Old overhanging planes were cropped by the old frame. Constrain them explicitly.
                    pass # revised carrier has explicitly bounded islands
                if n in ('GND','/GND') and ly in ((q('In2.Cu'),) if m in flipped else (q('In1.Cu'),q('In4.Cu'))) and m not in ('guard','battery','carrier'):continue
                # Interlocked sections can have overlapping source polygon extents.
                # Give section ground fills distinct low priorities; preserve the
                # source ordering of functional islands above them. No DRC waiver.
                if m not in ('usb-argo','carrier'):
                    old=int(kid(a,'priority')[1]) if kids(a,'priority') else 0
                    for v in kids(a,'priority'):a.remove(v)
                    a.append(['priority',str((0 if n in ('GND','/GND') else 20)+old*10+list(modules).index(m))])
                if m=='usb-argo' and n=='H1_VBUS':
                    for v in kids(a,'priority'):a.remove(v)
                    a.append(['priority','900'])
            if a[0]=='footprint' and m!='carrier':
                r=prop(a,'Reference');r[2]=q(rr(m,val(r[2])));
                if m=='usb-argo':
                    a[1]=a[1].replace('argo-v2-easyedapro:','usb-argo-lib:');at=kid(a,'at');r=val(prop(a,'Reference')[2]);dest={'R604':(157,118),'R605':(157,119.4),'Q602':(161,119.4),'C601':(165,116),'C53':(159.5,112)}
                    if r in dest:at[1:3]=list(map(str,dest[r]))
                for pth in kids(a,'path'):pth[1]=q('/'+uid('sheet:'+m)+(val(pth[1]) if m=='usb-argo' else '/'+uid(m+':sch:'+val(pth[1]).split('/')[-1])))
                if kids(a,'path'):
                    a[:]=[v for v in a if not isinstance(v,list) or v[0] not in ('sheetname','sheetfile')];a.extend([['sheetname',q(m)],['sheetfile',q(m+'.kicad_sch')]])
            for v in walk(a):
                if v[0]=='net':v[1]=q(mapped(m,val(v[1])))
                if v[0] in ('layer','layers') and m not in ('carrier','usb-argo'):
                    lm={'In1.Cu':'In2.Cu','In2.Cu':'In3.Cu'} if m in ('battery','guard') or m in flipped else {'In2.Cu':'In3.Cu'}
                    for j in range(1,len(v)):
                        if isinstance(v[j],str) and val(v[j]) in lm:v[j]=q(lm[val(v[j])])
            for v in walk(a):
                if v[0]!='uuid':continue
                old=val(v[1]);tag=old
                if tag in seen:
                    ctx=prop(a,'Reference')[2] if a[0]=='footprint' else str(len(parts));tag=uid(m+':pcb:'+ctx+':'+old);assert tag not in seen;v[1]=q(tag)
                seen.add(tag)
            parts.append(a)
    kept={symid(p) for p in parts if kids(p,'uuid')};
    for g in kids(parts,'group'):
        members=kid(g,'members');members[1:]=[v for v in members[1:] if val(v) in kept]
    setup=kid(base,'setup');actual_stack=kid(setup,'stackup');setup.remove(actual_stack)
    stack=['stackup'];outer=kid(kid(load(file('battery','pcb')),'setup'),'stackup');stack+=kids(outer,'layer')[:3]
    for i,layer in enumerate(('F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu')):
        stack.append(parse(f'(layer "{layer}" (type "copper") (thickness {0.07 if i in (0,5) else 0.030}))'))
        if i<5:
            thickness=(.203,.25,.406,.25,.203)[i];kind='prepreg' if i%2==0 else 'core'
            stack.append(parse(f'(layer "dielectric {i+1}" (type "{kind}") (thickness {thickness})(material "FR4")(epsilon_r 4.5)(loss_tangent 0.02))'))
    stack+=kids(outer,'layer')[-3:]+kids(outer,'copper_finish')+kids(outer,'dielectric_constraints');setup.insert(1,actual_stack)
    for i,(a,b) in enumerate(zip(outline,outline[1:]+outline[:1])):parts.append(parse(f'(gr_line(start {a[0]} {a[1]})(end {b[0]} {b[1]})(stroke(width 0.05)(type solid))(layer "Edge.Cuts")(uuid "{uid("edge:"+str(i))}"))'))
    # Wide L4 distribution neck joins existing local 5 V islands, without crossing battery input or the unsafe side of either guard.
    parts.append(parse(f'(zone(net "+5V")(layer "In3.Cu")(priority 50)(uuid "{uid("5vbridge")}")(hatch edge 0.5)(connect_pads yes(clearance 0.22))(min_thickness 0.18)(fill yes(thermal_gap 0.3)(thermal_bridge_width 0.35))(polygon(pts '+''.join(f'(xy {x} {y})' for x,y in bridge)+')))'))
    for layer in ('In1.Cu','In4.Cu'):
        # Wrap the entire board; clearances around all non-GND pads/vias are applied by the native filler.
        parts.append(parse(f'(zone(net "GND")(layer "{layer}")(uuid "{uid(layer)}")(hatch edge 0.5)(connect_pads yes(clearance 0.22))(min_thickness 0.18)(fill yes(thermal_gap 0.3)(thermal_bridge_width 0.35))(polygon(pts '+''.join(f'(xy {x} {y})' for x,y in outline)+')))'))
    p=D/'tidyboard.kicad_pcb';save(p,base+parts);b=k.LoadBoard(str(p));from routes import join;join(b);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(str(p),b),'Cannot save filled/routed PCB'
if __name__=='__main__':schematic();board()

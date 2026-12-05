#!/usr/bin/env python3
"""Recreate the eMMC CM5 carrier from its recorded Argo derivative, never edit vendor/."""
import csv, io, json, os, re, subprocess, uuid
from pathlib import Path
import pcbnew as p
D=Path(__file__).resolve().parent
os.chdir(D)
W=D/'.work'; W.mkdir(exist_ok=True)
BASE='02f4280'
def original(n): return subprocess.check_output(['git','show',f'{BASE}:hardware/carrier/{n}']).decode()
def children(s):
    """Direct child S-expressions; leave strings, formatting and preserved UUIDs untouched."""
    depth=0
    for m in re.finditer(r'"(?:\\.|[^"\\])*"|[()]',s):
        t=m.group()
        if t=='(':
            if depth==1: start=m.start()
            depth+=1
        elif t==')':
            depth-=1
            if depth==1: yield s[start:m.end()]
def key(c): return re.match(r'\(([^\s)]+)',c)[1]
def wrap(kind,cs): return '('+kind+'\n'+'\n'.join(cs)+'\n)\n'
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'argo-carrier-block:'+s))
rows=list(csv.DictReader(io.StringIO(original('cm5-pads.csv'))))
NAME='CONN-SMD_DF40HC-3.0-100DS-0.4V-51'; MPN='DF40HC(3.0)-100DS-0.4V(51)'; DATA='https://www.lcsc.com/datasheet/C424649.pdf'; MNAME='CM5IO{colon}Raspberry-Pi-5-Compute-Module'
LIB=D/'argo-v2-easyedapro.pretty'; LIB.mkdir(exist_ok=True)
def sch():
    root=list(children(original('carrier.kicad_sch')))
    Path('carrier.kicad_sch').write_text(wrap('kicad_sch',[c for c in root if key(c)!='sheet' or '"cm5.kicad_sch"' in c]))
    items=list(children(original('cm5.kicad_sch'))); result=[]
    for c in items:
        k=key(c)
        if k in ('version','generator','generator_version','uuid','paper'):result.append(c)
        elif k=='lib_symbols': result.append(wrap('lib_symbols',[s for s in children(c) if s.startswith('(symbol "argo-v2-easyedapro:DF40HC')]))
        elif k=='symbol' and 'lib_id "argo-v2-easyedapro:DF40HC' in c:result.append(c)
    for row in rows:
        r,i,n=row['connector'],int(row['footprint_pad']),row['net']; left=i<=50
        x=(95.25 if r=='CN1' else 181.61)+(-8.89 if left else 8.89)
        y=179.07+(i-1 if left else 100-i)*2.54
        id=uid(f'sch-{r}.{i}')
        if n.startswith('unconnected-'):c=f'(no_connect (at {x:.2f} {y:.2f}) (uuid "{id}"))'
        else:
            ang=180 if left else 0
            c=f'(global_label "{n}" (shape bidirectional) (at {x:.2f} {y:.2f} {ang}) (effects (font (size 0.95 0.95)) (justify {"right" if left else "left"})) (uuid "{id}"))'
        result.append(c)
    result.append(f'(text "CM5 / eMMC — CN1 and CN2 are passive mating sockets.  +5V IN, GND RETURN, +3V3 OUT / GPIO_VREF." (exclude_from_sim no) (at 50 163 0) (effects (font (size 1.5 1.5)) (justify left)) (uuid "{uid("caption")}"))')
    Path('cm5.kicad_sch').write_text(part_fields(wrap('kicad_sch',result)))

def part_fields(s):
    return re.sub(r'\(property "Datasheet" "[^"]*"',f'(property "Datasheet" "{DATA}"',s).replace(f'(property "Manufacturer Part" "{NAME}"',f'(property "Manufacturer Part" "{MPN}"')

def field(k,v,pos,lay):return f'(property "{k}" "{v}" (at {pos} 0) (layer "{lay}") (effects (font (size 1 1) (thickness 0.15))))'
def rect(x1,y1,x2,y2,layer,w):return f'(fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))'
def footprint(name,body):
    path=LIB/(name+'.kicad_mod');path.write_text(wrap('footprint "'+name+'"',['(version 20260206)','(generator pcbnew)','(layer "F.Cu")',*body]))
def lands():
    # Local Argo flat numbering, actual (rather than nominal drawing) pad rectangles.
    body=['(attr smd)','(solder_mask_margin 0.05)','(solder_paste_ratio -0.052786)',field('Reference','REF**','-14.0 0','F.SilkS'),field('Value',NAME,'0 0','F.Fab'),rect(-11.3,-1.44,11.3,1.44,'F.Fab',0.1),rect(-11.8,-2.39,11.8,2.39,'F.CrtYd',0.05)]
    for x in (-11.42,11.42): body.append(f'(fp_line (start {x} -1.55) (end {x} 1.55) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))')
    # Physical MODULE pin 1/101 = Argo pad 100. Keep dot away from board edges.
    body.append('(fp_circle (center 10.55 -1.1) (end 10.75 -1.1) (stroke (width 0.12) (type solid)) (fill solid) (layer "F.SilkS"))')
    for i in range(1,101):
        x=9.8-(i-1 if i<=50 else 100-i)*0.4;y=1.54 if i<=50 else -1.54
        body.append(f'(pad "{i}" smd rect (at {x:.2f} {y}) (size 0.2 0.7) (layers "F.Cu" "F.Paste" "F.Mask"))')
    footprint(NAME,body)
    body=['(attr board_only exclude_from_pos_files exclude_from_bom)',field('Reference','REF**','16.5 -24','F.Fab'),field('Value','CM5 mounting','16.5 -22','F.Fab'),rect(-3.5,-51.5,36.5,3.5,'F.Fab',0.1)]
    for x in (0,33):
        for y in (0,-48):
            body.extend([f'(pad "" np_thru_hole circle (at {x} {y}) (size 2.7 2.7) (drill 2.7) (layers "*.Cu" "*.Mask"))',f'(fp_circle (center {x} {y}) (end {x+2.75} {y}) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))'])
    footprint(MNAME,body)

def xy(x,y):return p.VECTOR2I(round(x*1e6),round(y*1e6))
def nm(x):return round(x*1e6)
def mm(x):return x/1e6
def stack():
    lays=[]
    for i,(l,w) in enumerate(zip(('F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'),(.035,.0152,.0152,.0152,.0152,.035))):
        lays.append(f'(layer "{l}" (type "copper") (thickness {w}))')
        if i<5:
            typ=('prepreg','core','core','core','prepreg')[i];t=(.1164,.13,.9328,.13,.1164)[i]
            lays.append(f'(layer "dielectric {i+1}" (type "{typ}") (thickness {t}) (material "FR4") (epsilon_r 4.2) (loss_tangent 0.02))')
    def skin(side):
        v='Top' if side=='F' else 'Bottom'
        return [f'(layer "{side}.SilkS" (type "{v} Silk Screen"))',f'(layer "{side}.Paste" (type "{v} Solder Paste"))',f'(layer "{side}.Mask" (type "{v} Solder Mask") (color "Green") (thickness 0.01))']
    return wrap('stackup',skin('F')+lays+skin('B')[::-1]+['(copper_finish "ENIG")','(dielectric_constraints yes)'])

def board():
    old=original('carrier.kicad_pcb');items=[]
    for c in children(old):
        k=key(c)
        if k in ('version','generator','generator_version','general','layers','paper'):items.append(c)
        elif k=='setup':items.append(c.replace('(setup','(setup\n'+stack(),1))
        elif k in ('gr_line','gr_arc') and '"Edge.Cuts"' in c:items.append(c)
    tmp=W/'base.kicad_pcb';tmp.write_text(wrap('kicad_pcb',items));b=p.LoadBoard(str(tmp)); netobjs={};fds={}
    (W/'old.kicad_pcb').write_text(old);ob=p.LoadBoard(str(W/'old.kicad_pcb'))
    for ref in ('CN1','CN2','MODULE1'):
        of=ob.FindFootprintByReference(ref);nmfp=MNAME if ref=='MODULE1' else NAME
        f=p.FootprintLoad(str(LIB),nmfp); f.SetFPID(of.GetFPID());f.SetReference(ref);f.SetValue(of.GetValue());f.SetPath(of.GetPath());f.SetUuid(of.m_Uuid)
        b.Add(f);f.Flip(p.VECTOR2I(0,0),p.FLIP_DIRECTION_TOP_BOTTOM);f.SetOrientationDegrees(of.GetOrientationDegrees());f.SetPosition(of.GetPosition() if ref=='MODULE1' else xy(147.116,125.466 if ref=='CN1' else 91.466));fds[ref]=f
        if ref=='MODULE1':continue
        for fld in of.GetFields():
            k=fld.GetName()
            if k not in ('Reference','Value','Description') and not k.startswith('JLC_'):
                value={'Datasheet':DATA, 'Manufacturer Part':MPN}.get(k,fld.GetText());f.SetField(k,value);f.GetField(k).SetVisible(False)
        for pad in f.Pads():
            op=of.FindPadByNumber(pad.GetNumber());n=op.GetNetname();pad.SetPinFunction(op.GetPinFunction());pad.SetPinType(op.GetPinType());pad.SetUuid(op.m_Uuid)
            if n not in netobjs:
                obj=p.NETINFO_ITEM(b,n);b.Add(obj);netobjs[n]=obj
            pad.SetNet(netobjs[n])
    def track(n,start,end,width,layer=p.B_Cu):
        s=p.PCB_TRACK(b);s.SetStart(xy(*start));s.SetEnd(xy(*end));s.SetWidth(nm(width));s.SetLayer(layer);s.SetNet(netobjs[n]);b.Add(s)
    def via(n,pt,dia=.55,dr=.30):
        v=p.PCB_VIA(b);v.SetPosition(xy(*pt));v.SetWidth(nm(dia));v.SetDrill(nm(dr));v.SetNet(netobjs[n]);b.Add(v)
    for ref in ('CN1','CN2'):
        for pd in fds[ref].Pads():
            x,y=map(mm,pd.GetPosition());n=pd.GetNetname();i=int(pd.GetNumber());toward=1 if i<=50 else -1
            if n=='GND':
                pt=(x,y+toward*.85);track(n,(x,y),pt,.20);via(n,pt)
            if n=='+5V':
                # Spread six 0.30-mm holes on two rows, common plate both before and after barrels.
                busY=y-.76;pt=(x,y-(.9 if i%2 else 1.57));track(n,(x,y),(x,busY),.20);track(n,(x,busY),pt,.26);via(n,pt,.60)
                if i<62:track(n,(x,busY),(x+.4,busY),.55)
            if n=='+3V3':
                pt=(x,y+.80);track(n,(x,y),pt,.20)
                if i!=39:track(n,pt,(x+(.4 if i==43 else 1.2),pt[1]),.25)
    # Internal power and low-Z ground; use actual sized planes only, not oversized zone edges.
    for name,layer in [('GND',p.In1_Cu),('GND',p.In4_Cu),('+5V',p.In3_Cu)]:
        z=p.ZONE(b);z.SetLayer(layer);z.SetNet(netobjs[name]);z.SetLocalClearance(nm(.25));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.SetMinThickness(nm(.25));outline=z.Outline();outline.NewOutline()
        for x,y in ((122.116,88.466),(177.116,88.466),(177.116,128.466),(122.116,128.466)):outline.Append(nm(x),nm(y))
        b.Add(z)
    # Stable identities for new geometry; retain all original schematic/footprint/pad links.
    for t in b.GetTracks():
        t.SetUuid(p.KIID(uid(f'{t.GetClass()}-{t.GetNetname()}-{t.GetLayer()}-{t.GetStart()}-{t.GetEnd()}')))
    for z in b.Zones():z.SetUuid(p.KIID(uid(f'plane-{z.GetLayer()}')))
    for f in fds.values():
        for pd in f.Pads():
            if not pd.GetNumber():pd.SetUuid(p.KIID(uid(f'mount-{pd.GetPosition()}')))
        for g in f.GraphicalItems():g.SetUuid(p.KIID(uid(f'{f.GetReference()}-{g.GetLayer()}-{g.GetShapeStr()}-{g.GetStart()}-{g.GetEnd()}')))
        for g in f.GetFields():g.SetUuid(p.KIID(uid(f'{f.GetReference()}-field-{g.GetName()}')))
    b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(W/'new.kicad_pcb'),b)
    Path('carrier.kicad_pcb').write_bytes((W/'new.kicad_pcb').read_bytes())

def project():
    # Tighten the floor for this block; do not change native ERC/DRC severities.
    j=json.loads(original('carrier.kicad_pro'));j['sheets']=[s for s in j['sheets'] if s[1] in ('CM5 Connector','Mainboard')]
    j['board']['design_settings']['rules'].update(min_clearance=.20,min_via_annular_width=.125,min_via_diameter=.55,min_silk_clearance=.10)
    cfg=j['net_settings'];cls=dict(cfg['classes'][0]);cls.update(name='USB90',priority=0,diff_pair_width=.20,diff_pair_gap=.25);cfg['classes'].append(cls)
    cfg['netclass_patterns']=[{'netclass':'USB90','pattern':f'{name}_{side}'} for name in ('USB30_D','USB31_D','USB30_RX','USB30_TX','USB31_RX','USB31_TX','USB2') for side in ('P','N')]
    Path('carrier.kicad_pro').write_text(json.dumps(j,indent=2,ensure_ascii=False)+'\n')
    symbol='argo-v2-easyedapro.kicad_sym'; Path(symbol).write_text(part_fields(wrap('kicad_symbol_lib',[c for c in children(original(symbol)) if key(c)!='symbol' or c.startswith('(symbol "DF40HC')])))

if __name__=='__main__':sch();lands();project();board()

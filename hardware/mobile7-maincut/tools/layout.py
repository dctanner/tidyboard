#!/usr/bin/env python3
"""Hand-routed parallel current paths/Kelvin. Import the checked routing session for signals."""
from design import *
import pcbnew as k, sys, os, json, re, tempfile, subprocess, xml.etree.ElementTree as ET
m=k.FromMM;F=k.F_Cu;B=k.B_Cu;dest=root/'maincut.kicad_pcb';W=40;H=23.6
pt=lambda p:k.VECTOR2I(m(p[0]),m(p[1]))
xy=lambda p:(p.x/1e6,p.y/1e6)
base=root.parent/'size25-six';work=Path(os.environ.get('CUT_WORK',root/'.work'));work.mkdir(exist_ok=True,parents=True)
def project():
    pro=json.loads((base/'tidyboard.kicad_pro').read_text());pro['meta']['filename']='maincut.kicad_pro';pro['board']['design_settings']['drc_exclusions']=[];pro['net_settings']['netclass_patterns']=[];pro['net_settings']['classes']=pro['net_settings']['classes'][:1];pro['sheets']=[[uid('sheet'),'Root']];(root/'maincut.kicad_pro').write_text(json.dumps(pro,indent=2)+'\n');(root/'fp-lib-table').write_text('(fp_lib_table(version 7)\n'+''.join(f'(lib (name "{n}")(type "KiCad")(uri "${{KICAD10_FOOTPRINT_DIR}}/{n}.pretty")(options "")(descr ""))\n' for n in sorted({p.fp.split(':')[0] for p in parts.values()}))+')\n')
def initial():
    project();subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(work/'nets.xml'),str(root/'maincut.kicad_sch')],check=True);b=k.BOARD();b.SetFileName(str(dest));b.SetCopperLayerCount(6);nets={};pm={};fps={}
    for n in ET.parse(work/'nets.xml').findall('./nets/net'):
        t=k.NETINFO_ITEM(b,n.get('name'));b.Add(t);nets[n.get('name')]=t
        for nd in n:pm[nd.get('ref'),nd.get('pin')]=t,nd.get('pinfunction',''),nd.get('pintype','')
    boxes=[];fixed=['U940','U941','TP940','TP941','TP942','TP943'];order=sorted(parts.values(),key=lambda p:(p.ref not in fixed,0 if p.ref[0] in 'UQY' else 1 if p.ref.startswith('TP') else 2,p.ref));
    for p in order:
        lib,n=p.fp.split(':');a=k.FootprintLoad(str(Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(lib+'.pretty')),n);assert a,p.fp;a.SetFPID(k.LIB_ID(lib,n));a.SetReference(p.ref);a.SetValue(p.value);a.SetPath(k.KIID_PATH('/'+uid(p.ref)));a.SetBoardOnly(False);a.SetPosition(pt(p.xy));a.SetOrientationDegrees(p.rot);a.Reference().SetVisible(False);a.Value().SetVisible(False);field=k.PCB_FIELD(a,k.FIELD_T_USER,'MPN');field.SetText(p.mpn);field.SetVisible(False);a.Add(field);b.Add(a);fps[p.ref]=a
        bottom=p.ref in ['R'+str(i) for i in range(947,960)]+['C946','R939'];side=B if bottom else F
        if bottom:a.Flip(a.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
        bb=a.GetCourtyard(side).BBox();L,T,R,D=[v/1e6 for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())];
        for i,j in sorted(((i,j) for i in range(-50,51) for j in range(-50,51)),key=lambda t:(t[0]**2+t[1]**2,t)):
            dx,dy=i*.25,j*.25;l,t,r,d=L+dx,T+dy,R+dx,D+dy
            if min(l,t)<.35 or r>W-.35 or d>H-.35 or any(l<x2+.20 and r>x1-.20 and t<y2+.20 and d>y1-.20 for x1,y1,x2,y2,s in boxes if s==side):continue
            assert p.ref not in fixed or (i,j)==(0,0);a.SetPosition(a.GetPosition()+pt((dx,dy)));boxes.append((l,t,r,d,side));break
        else:raise RuntimeError('no placement '+p.ref)
        for pad in a.Pads():
            if pad.GetNumber():
                t,name,typ=pm[p.ref,pad.GetNumber()];pad.SetNet(t);pad.SetPinFunction(name);pad.SetPinType(typ)
    for a,c in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
        e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(pt(a));e.SetEnd(pt(c));e.SetLayer(k.Edge_Cuts);e.SetWidth(m(.05));b.Add(e)
    def wire(n,w,*pts,layer=F):
        for a,c in zip(pts,pts[1:]):
            if a==c:continue
            t=k.PCB_TRACK(b);t.SetLayer(layer);t.SetWidth(m(w));t.SetStart(pt(a));t.SetEnd(pt(c));t.SetNet(nets[n]);b.Add(t)
    def via(n,p):v=k.PCB_VIA(b);v.SetWidth(m(.65));v.SetDrill(m(.3));v.SetPosition(pt(p));v.SetNet(nets[n]);b.Add(v)
    for r in ['U940','U941']:
        a=fps[r];xp=xy(a.GetPosition())[0]
        for i,j in [(4,5),(16,17)]:
            p=a.FindPadByNumber(str(i));q=a.FindPadByNumber(str(j));wire(p.GetNetname(),.25,xy(p.GetPosition()),xy(q.GetPosition()))
        for idx,pins,s in [(1,[1,2,3],-1),(0,[18,19,20],1)]:
            tp=fps['TP'+str(940+(2 if r=='U941' else 0)+idx)];n=tp.FindPadByNumber('1').GetNetname();anchor=xy(tp.GetPosition());ym=3.75;x=xp+s*4.9
            for i in pins:
                px,py=xy(a.FindPadByNumber(str(i)).GetPosition());wire(n,.4,(px,py),(xp+s*3.9,py));wire(n,.55,(xp+s*3.9,py),(x,py));wire(n,.6,(x,py),(x,ym))
            wire(n,1.6,(x,ym),anchor)
            for ix in [5.3,6.1,6.9]:
                for dy in [-.65,.65]:
                    vp=(xp+s*ix,ym+dy);via(n,vp);wire(n,.55,(vp[0],ym),vp);wire(n,.55,(x,ym),(vp[0],ym))
    gp=xy(fps['TP945'].FindPadByNumber('1').GetPosition());gv=(gp[0]+.9,gp[1]);via(G,gv);wire(G,.28,gp,gv)
    with (root/'placement.csv').open('w') as f:
        f.write('ref,x_mm,y_mm,rotation_deg,side\n');f.writelines(f'{ref},{xy(a.GetPosition())[0]:.3f},{xy(a.GetPosition())[1]:.3f},{a.GetOrientationDegrees()},{"B" if a.IsFlipped() else "F"}\n' for ref,a in sorted(fps.items()))
    k.SaveBoard(str(dest),b);assert k.ExportSpecctraDSN(b,str(work/'maincut.dsn'))
def final():
    b=k.LoadBoard(str(dest));assert k.ImportSpecctraSES(b,str(root/'evidence/maincut.ses'))
    def zone(n,l,x1,x2,y1,y2,pri):
        z=k.ZONE(b);z.SetLayer(l);z.SetNet(b.FindNet(n));z.SetLocalClearance(m(.2));z.SetMinThickness(m(.2));z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetAssignedPriority(pri);z.SetIslandRemovalMode(k.ISLAND_REMOVAL_MODE_ALWAYS);o=z.Outline();o.NewOutline()
        for x,y in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]:o.Append(m(x),m(y))
        b.Add(z)
    for l in (F,k.In1_Cu,k.In4_Cu,B):
        for xp,ni,no in [(10,'RUN_IN','RUN_OUT'),(30,'FIVE_IN','FIVE_OUT')]:
            zone(no,l,xp-8.8,xp-2.0,.55,4.54,1);zone(ni,l,xp+2.0,xp+8.8,.55,4.54,1)
    for l in [F,k.In1_Cu,k.In4_Cu,B]:zone(G,l,.55,W-.55,.55,H-.55,0)
    k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(dest),b)
    text=dest.read_text();stack=re.search(r'\n\t\t\(stackup\n.*?\n\t\t\)',(base/'tidyboard.kicad_pcb').read_text(),re.S).group(0);assert '(stackup' not in text;dest.write_text(text.replace('(setup','(setup'+stack,1))
if __name__=='__main__':{'new':initial,'finish':final}[sys.argv[1]]()

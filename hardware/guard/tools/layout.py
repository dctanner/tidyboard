#!/usr/bin/env python3
"""Editable four-layer section, hand power routes, limited signal routing via Specctra session."""
from design import *
import os,sys,re,json,xml.etree.ElementTree as ET
import pcbnew as k
m=k.FromMM;F=k.F_Cu;B=k.B_Cu; W,H=60,38
pt=lambda xy:k.VECTOR2I(m(xy[0]),m(xy[1])); dest=root/'guard.kicad_pcb'; wr=root/'.work'
def new():
    b=k.BOARD();b.SetFileName(str(dest));b.SetCopperLayerCount(4);s=b.GetDesignSettings();s.m_MinClearance=m(.15);s.m_TrackMinWidth=m(.16);s.m_ViasMinSize=m(.55);s.m_MinThroughDrill=m(.25)
    nets={};pm={};fps={}
    for ne in ET.parse(wr/'guard.xml').findall('./nets/net'):
        n=ne.get('name');t=k.NETINFO_ITEM(b,n);b.Add(t);nets[n]=t
        for nd in ne:pm[nd.get('ref'),nd.get('pin')]=(t,nd.get('pinfunction',''),nd.get('pintype',''))
    fixed={'U905','Q900','TP900','TP902','TP903','TP904','TP901','C911'};boxes=[]
    for p in sorted(parts.values(),key=lambda p:(p.ref not in fixed,0 if p.ref[0] in 'UDQ' or p.ref in ['R921','SW900'] else 1,p.ref)):
        lib,fp=p.fp.split(':');loc=(root/'GuardParts.pretty' if lib=='GuardParts' else Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(lib+'.pretty'));a=k.FootprintLoad(str(loc),fp);assert a,p.fp;a.SetFPID(k.LIB_ID(lib,fp));a.SetReference(p.ref);a.SetValue(p.value);a.SetPath(k.KIID_PATH('/'+uid(p.ref)));a.SetBoardOnly(False);a.SetPosition(pt(p.xy));a.SetOrientationDegrees(p.rot);a.Reference().SetVisible(False);a.Value().SetVisible(False);b.Add(a);fps[p.ref]=a
        for pd in a.Pads():
            if not pd.GetNumber():continue
            nt,nm,typ=pm[p.ref,pd.GetNumber()];pd.SetNet(nt);pd.SetPinFunction(nm);pd.SetPinType(typ)
        bb=a.GetCourtyard(F).BBox();bb=bb if bb.GetWidth() else a.GetBoundingBox(False,False)
        for i,j in sorted(((i,j) for i in range(-60,61) for j in range(-60,61)),key=lambda v:(v[0]**2+v[1]**2,abs(v[1]),v)):
            dx,dy=i*.25,j*.25;L,T,R,Bot=[v/1e6 for v in [bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom()]];L+=dx;R+=dx;T+=dy;Bot+=dy
            if min(L,T)<.2 or R>W-.2 or Bot>H-.2 or any(L<r+.12 and R>l-.12 and T<d+.12 and Bot>t-.12 for l,t,r,d in boxes):continue
            if p.ref in fixed:assert i==j==0,(p.ref,L,T,R,Bot)
            a.SetPosition(a.GetPosition()+pt((dx,dy)));boxes.append((L,T,R,Bot));break
        else:raise ValueError(p.ref)
    for a,c in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
        e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(pt(a));e.SetEnd(pt(c));e.SetWidth(m(.05));e.SetLayer(k.Edge_Cuts);b.Add(e)
    def xy(r,p):v=fps[r].FindPadByNumber(str(p)).GetPosition();return v.x/1e6,v.y/1e6
    def wire(n,w,*pts,layer=F):
        for a,c in zip(pts,pts[1:]):
            if a==c:continue
            tr=k.PCB_TRACK(b);tr.SetNet(nets[n]);tr.SetLayer(layer);tr.SetStart(pt(a));tr.SetEnd(pt(c));tr.SetWidth(m(w));b.Add(tr)
    def via(n,xy):v=k.PCB_VIA(b);v.SetPosition(pt(xy));v.SetWidth(m(.65));v.SetDrill(m(.3));v.SetNet(nets[n]);b.Add(v)
    wire(PACK,1.2,xy('Q900',3),(3.95,7.28));wire(PACK,2.4,(3.95,7.28),xy('TP900',1));wire(RUN,2.8,xy('Q900',2),xy('TP902',1));
    # RPW pin 5/6 are *continuous* 2.4 mm longitudinal lands. Escape both ends, not sideways through controls.
    for n,sg,r in [(VIN,-1,'TP903'),(OUT,1,'TP904')]:
        x,y=xy('U905',5 if sg<0 else 6);tx,ty=xy(r,1)
        for dy in [-1,1]:
            a=(x,y+dy*1.5);c=(x+sg*.5,y+dy*2);e=(x+sg*1.3,y+dy*2);f=(tx,ty)
            wire(n,.29,(x,y),a);wire(n,.29,a,c);wire(n,.8,c,e);wire(n,.95,e,f);via(n,e)
    wire(net('ILM'),.18,xy('U905',9),(41.75,5.775));via(net('ILM'),(41.75,5.775))
    wire(OUT,1.7,xy('TP904',1),xy('C911',1));
    for n,ref in [(PACK,'TP900'),(RUN,'TP902'),(G,'TP901'),(VIN,'TP903'),(OUT,'TP904')]:
        x,y=xy(ref,1)
        for dx in [-.65,0,.65]:
            for dy in [-.65,0,.65]:via(n,(x+dx,y+dy))
    k.SaveBoard(str(dest),b);assert k.ExportSpecctraDSN(b,str(wr/'guard.dsn'))
    f=wr/'guard.dsn';f.write_text(f.read_text().replace('(layer In1.Cu\n      (type signal)','(layer In1.Cu\n      (type power)').replace('(clearance 200)','(clearance 150)'))

def finish():
    b=k.LoadBoard(str(dest));assert k.ImportSpecctraSES(b,str(wr/'guard.ses'))
    # Explicit ground escapes out of the two pockets between the independent power paths.
    for a,end in [((39.1,6.7),(38.6,6.8)),((40.9,6.225),(42.02,6.52))]:
        t=k.PCB_TRACK(b);t.SetLayer(F);t.SetNet(b.FindNet(G));t.SetStart(pt(a));t.SetEnd(pt(end));t.SetWidth(m(.17));b.Add(t);v=k.PCB_VIA(b);v.SetNet(b.FindNet(G));v.SetPosition(pt(end));v.SetWidth(m(.55));v.SetDrill(m(.25));b.Add(v)
    for t in b.GetTracks():
        if t.GetClass()=='PCB_TRACK' and t.GetWidth()<m(.15):t.SetWidth(m(.15))
        if t.GetClass()=='PCB_TRACK' and t.GetNetname()==net('AON5') and t.GetLayer()==F:
            for get,set_ in [(t.GetStart,t.SetStart),(t.GetEnd,t.SetEnd)]:
                p=get()
                if abs(p.x/1e6-23.4495)<.001 and 16.3<p.y/1e6<16.5:set_(p+pt((.045,0)))
    def zone(n,l,x1,y1,x2,y2,pri=0):
        z=k.ZONE(b);z.SetLayer(l);z.SetNet(b.FindNet(n));z.SetLocalClearance(m(.2));z.SetMinThickness(m(.18));z.SetPadConnection(k.ZONE_CONNECTION_FULL);z.SetAssignedPriority(pri);o=z.Outline();o.NewOutline();
        for x,y in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]:o.Append(m(x),m(y))
        b.Add(z)
    for l in (F,k.In1_Cu,B):zone(G,l,.12,.12,W-.12,H-.12)
    for l in (F,k.In2_Cu,B):
        zone(PACK,l,.4,5.6,5.9,9.2,1);zone(RUN,l,8.5,.4,21.9,8.7,1);zone(VIN,l,33,.4,39.72,8.5,1);zone(OUT,l,40.28,.4,52.7,8.5,1)
    k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(dest),b)
    # KiCad generic stackup defaults to 35 μm; explicitly request 70 μm finished outer copper.
    t=dest.read_text();stack='(stackup (layer "F.SilkS" (type "Top Silk Screen")) (layer "F.Paste" (type "Top Solder Paste")) (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01)) (layer "F.Cu" (type "copper") (thickness 0.07)) (layer "dielectric 1" (type "prepreg") (thickness 0.18)(material "FR4")(epsilon_r 4.3)(loss_tangent 0.02)) (layer "In1.Cu"(type "copper")(thickness .035)) (layer "dielectric 2"(type "core")(thickness 1.01)(material "FR4")(epsilon_r 4.3)(loss_tangent .02)) (layer "In2.Cu"(type "copper")(thickness .035)) (layer "dielectric 3"(type "prepreg")(thickness .18)(material "FR4")(epsilon_r 4.3)(loss_tangent .02)) (layer "B.Cu"(type "copper")(thickness .07)) (layer "B.Mask"(type "Bottom Solder Mask")(thickness .01)) (layer "B.Paste"(type "Bottom Solder Paste")) (layer "B.SilkS"(type "Bottom Silk Screen")))';assert '(stackup' not in t;dest.write_text(t.replace('(setup','(setup '+stack,1))
if __name__=='__main__':{'new':new,'finish':finish}[sys.argv[1]]()

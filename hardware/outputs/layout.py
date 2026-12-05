#!/usr/bin/env python3
"""KiCad 10 PCB generator: new := placement + power escapes + Specctra DSN;
finish := import a route session, add connected planes, save editable copper.
Footprint/net association is read from KiCad's schematic XML export, not guessed.
"""
from capture import *
import pcbnew as k,xml.etree.ElementTree as ET
m=k.FromMM
def pt(x,y):return k.VECTOR2I(m(x),m(y))
def make(name,stage):
    dest=root/name/(name+'.kicad_pcb'); wr=root/'.work'; W,H=sizes[name];F=k.F_Cu;B=k.B_Cu
    if stage=='new':
        b=k.BOARD(); b.SetFileName(str(dest)); b.SetCopperLayerCount(4);d=b.GetDesignSettings();d.m_MinClearance=m(.15);d.m_TrackMinWidth=m(.15);d.m_ViasMinSize=m(.55);d.m_MinThroughDrill=m(.25)
        data=ET.parse(wr/(name+'.xml'));nets={};pmap={};fps={}
        for net in data.findall('./nets/net'):
            n=net.get('name');v=k.NETINFO_ITEM(b,n);b.Add(v);nets[n]=v
            for nd in net:pmap[nd.get('ref'),nd.get('pin')]=(v,nd.get('pinfunction',''),nd.get('pintype',''))
        for p in blocks[name].values():
            lib,fpn=p.fp.split(':');loc=root/'OutputParts.pretty' if lib=='OutputParts' else Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(lib+'.pretty'); fp=k.FootprintLoad(str(loc),fpn); assert fp,p.fp;fp.SetFPID(k.LIB_ID(lib,fpn)); fp.SetReference(p.ref);fp.SetValue(p.value);fp.SetPath(k.KIID_PATH('/'+uid(p.ref))); fp.SetBoardOnly(False);fp.SetPosition(pt(*p.xy));fp.SetOrientationDegrees(p.rot);fp.Reference().SetVisible(False);fp.Value().SetVisible(False);b.Add(fp);fps[p.ref]=fp
            for pad in fp.Pads():
                if pad.GetNumber():
                    net,func,typ=pmap[p.ref,pad.GetNumber()];pad.SetNet(net);pad.SetPinFunction(func);pad.SetPinType(typ)
        # Preserve the critical cells; move passives only enough to clear actual loaded courtyards.
        placed=[]; critical={'U500','U510','L510','U530','U540','J530','J540','D530','D540','TP530','TP531','TP540','TP541','C514','C520'}
        for ref in sorted(fps,key=lambda r:(r not in critical,r)):
            fp=fps[ref]; orig=fp.GetPosition(); bb=fp.GetCourtyard(k.F_Cu).BBox();
            if not bb.GetWidth():bb=fp.GetBoundingBox(False,False)
            options=sorted(((i,j) for i in range(-24,25) for j in range(-24,25)),key=lambda v:(v[0]**2+v[1]**2,abs(v[0]),v))
            for dx,dy in options:
                dx*=.25;dy*=.25; box=(k.ToMM(bb.GetLeft())+dx,k.ToMM(bb.GetTop())+dy,k.ToMM(bb.GetRight())+dx,k.ToMM(bb.GetBottom())+dy)
                if ref in critical and (dx or dy):raise ValueError((ref,'critical mechanical conflict',box,placed))
                if not ref.startswith('J') and (box[0]<.15 or box[1]<.15 or box[2]>W-.15 or box[3]>H-.15):continue
                if any(box[0]<b2+.06 and box[2]>b0-.06 and box[1]<b3+.06 and box[3]>b1-.06 for b0,b1,b2,b3 in placed):continue
                fp.SetPosition(orig+pt(dx,dy));placed.append(box);break
            else:raise ValueError(ref)
        for a,c in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
            e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(pt(*a));e.SetEnd(pt(*c));e.SetLayer(k.Edge_Cuts);e.SetWidth(m(.05));b.Add(e)
        def wire(n,layer,width,*points):
            for a,c in zip(points,points[1:]):
                if a==c:continue
                t=k.PCB_TRACK(b);t.SetLayer(layer);t.SetNet(nets[n]);t.SetStart(pt(*a));t.SetEnd(pt(*c));t.SetWidth(m(width));b.Add(t)
        def via(n,xy):
            v=k.PCB_VIA(b);v.SetPosition(pt(*xy));v.SetWidth(m(.64));v.SetDrill(m(.30));v.SetNet(nets[n]);b.Add(v)
        def xy(r,p):
            c=fps[r].FindPadByNumber(str(p)).GetPosition();return (k.ToMM(c.x),k.ToMM(c.y))
        if name=='rail5':
            wire(PACK,F,2.2,xy('TP500',1),(2.7,6.0),xy('F500',1));wire('BUCK_VIN',F,2.2,xy('F500',2),(10.3,5),(14.3,7.9));wire('BUCK_VIN',F,1.15,(14.3,7.9),xy('U500',2));wire(V5,F,1.2,xy('U500',4),(17.7,7.3));wire(V5,F,2.4,(17.7,7.3),(20,5),(24,5),(27,8),xy('TP502',1));wire(G,F,1.2,xy('U500',3),(16,13));wire(G,F,2,(16,13),xy('TP501',1));wire('BUCK_VIN',F,1,xy('U500',2),(14.3,12),xy('C500',1));wire(V5,F,1,xy('U500',4),(17.7,13.6),xy('C501',1))
            for net,r in [(G,'TP501'),(V5,'TP502')]:
                x,y=xy(r,1)
                for dx in [-.6,.6]:
                    for dy in [-.6,.6]:via(net,(x+dx,y+dy))
        if name=='servo12':
            # 0.25 mm switch lands widen immediately north into the inductor ends.
            for x,net,destx in [(17.46,'S_SW1',15.59),(18.54,'S_SW2',20.41)]:
                wire(net,F,.25,(x,14),(x,11.85)); wire(net,F,.5,(x,11.85),(x,11.3));wire(net,F,.8,(x,11.3),(destx,9.4),(destx,8.4))
            # Thermal / supply via banks. Filled, capped via-in-pad process required.
            for n,r,p in [(PACK,'C511',1),(PACK,'C512',1),('S_PRE','C523',1),('S_PRE','C524',1),('S_PRE','R510',1),(V12,'R510',2),(G,'C511',2),(G,'C524',2),(G,'C518',2)]:
                x,y=xy(r,p)
                for dx in [-.34,.34]:via(n,(x+dx,y))
            wire(G,F,.25,(18,14),(18,16.3));via(G,(18,16.3));wire(G,F,.42,(18,16.3),(18,17.05));via(G,(18,17.05))
            for x,n,r in [(16.96,PACK,'C514'),(19.04,'S_PRE','C520')]:
                wire(n,F,.25,(x,14),(x,16.18));wire(n,F,.38,(x,16.18),xy(r,1))
            for n,r,i in [('S_PRE','R511',1),(V12,'R512',2)]:wire(n,F,.2,xy('R510',i),xy(r,1))
            for n,r in [(PACK,'TP510'),(G,'TP511'),(V12,'TP512')]:
                x,y=xy(r,1)
                for dx in [-.55,.55]:
                    for dy in [-.55,.55]:via(n,(x+dx,y+dy))
        if name=='usbhosts':
            for n,x in [(530,12),(540,36)]:
                u='U'+str(n); wire(V5,F,.25,xy(u,2),xy(u,3),xy(u,4),xy(u,5));wire(('P0' if n==530 else 'P1')+'_VBUS',F,.28,xy(u,14),xy(u,15));
                j='J'+str(n);d='D'+str(n);pre='P'+str(int(n==540))+'_'; dp='USB3'+str(int(n==540))+'_D_P'; dm=dp[:-1]+'N'
                # Two continuous same-layer companions to flow-through TVS. Short underside
                # fan-in for mirrored D-: no centimetre-long stubs to the second orientation.
                wire(dp,F,.2,xy(j,'A6'),(x-.25,14.8),(x-.95,14.1),xy(d,1)); wire(dm,F,.2,xy(j,'A7'),(x+.25,14.8),(x+.95,14.1),xy(d,3));
                wire(dp,F,.2,xy(j,'A6'),(x-.25,17.35),(x+.05,17.65),(x+.45,17.65),(x+.75,17.35),xy(j,'B6'))
                for pn,dx,dy in [('A7',.48,15.15),('B7',-.98,17.57)]:wire(dm,F,.2,xy(j,pn),(xy(j,pn)[0],dy+.24 if pn=='A7' else dy-.24),(x+dx,dy));via(dm,(x+dx,dy))
                wire(dm,B,.2,(x+.48,15.15),(x+.48,16.11),(x-.98,17.57));wire(dp,F,.2,xy(d,1),xy(d,6));wire(dm,F,.2,xy(d,3),xy(d,4));via(pre+'VBUS',xy(d,5));via(G,xy(d,2));wire(dp,F,.2,xy(d,6),xy('TP'+str(n),1));wire(dm,F,.2,xy(d,4),xy('TP'+str(n+1),1));
                for pn in ['A4','A9']:
                    xp,yp=xy(j,pn); wire(pre+'VBUS',F,.45,(xp,yp),(xp,yp-1.45));via(pre+'VBUS',(xp,yp-1.45));
                xv,yv=xy(u,15); wire(pre+'VBUS',F,.32,(xv,yv),(xv+.9,yv));via(pre+'VBUS',(xv+.9,yv));wire(pre+'VBUS',B,.8,(xv+.9,yv),(xv+.9,13.1),(x-2.4,14.87));wire(pre+'VBUS',B,.7,(x-2.4,14.87),(x-1.65,14.12),(x+1.65,14.12),(x+2.4,14.87));
                for r,pn in [('C'+str(n+1),1),('R'+str(n),1)]:
                    a=xy(r,pn);via(V5,a)
            for dx in [-.6,.6]:
                for dy in [-.6,.6]:
                    xv,yv=xy('TP553',1);via(V5,(xv+dx,yv+dy))
        k.SaveBoard(str(dest),b)
        if name=='usbhosts':b.SetCopperLayerCount(2) # outer routing only; saved board stays four-layer
        assert k.ExportSpecctraDSN(b,str(wr/(name+'.dsn')))
    else:
        b=k.LoadBoard(str(dest));assert k.ImportSpecctraSES(b,str(wr/(name+'.ses'))); g=k.ZONE_CONNECTION_FULL
        # Some Specctra routes ignore a power-layer hint. Keep L2 continuously available
        # to ground (ignore via antipads). Native redraw + DRC verifies each relocation.
        from reference_plane import reserve
        reserve(b)
        def zone(n,layer,x1,y1,x2,y2,priority=0):
            net=b.FindNet(n); assert net,n;z=k.ZONE(b);z.SetLayer(layer);z.SetNet(net);z.SetLocalClearance(m(.20));z.SetMinThickness(m(.18));z.SetPadConnection(g);z.SetAssignedPriority(priority);o=z.Outline();o.NewOutline();
            for x,y in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]:o.Append(m(x),m(y))
            b.Add(z)
        zone(G,k.In1_Cu,.1,.1,W-.1,H-.1);zone(G,B,.1,.1,W-.1,H-.1)
        if name=='rail5':
            zone(V5,k.In2_Cu,16.7,.1,W-.1,H-.1);zone('BUCK_VIN',k.In2_Cu,.1,.1,15.15,H-.1);zone(V5,F,16.8,3.5,W-.2,11.1);zone('BUCK_VIN',F,8,2,15,14)
        if name=='usbhosts':zone(V5,k.In2_Cu,.1,.1,W-.1,H-.1);zone(G,F,.1,.1,W-.1,H-.1)
        if name=='servo12':
            zone(PACK,k.In2_Cu,.1,.1,17.1,H-.1);zone(V12,k.In2_Cu,28,.1,W-.1,H-.1);zone('S_PRE',F,18.92,13.6,36,21.95);zone('S_PRE',k.In2_Cu,19,14,29.2,22.4,1);zone(V12,F,30.6,21.3,W-.1,H-.1);zone(PACK,F,1,13.4,17.1,23.8);zone(G,F,.1,.1,W-.1,H-.1); # priorities below
            for z in b.Zones():
                if z.GetLayer()==F and z.GetNetname()!=G:z.SetAssignedPriority(1)
        k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(dest),b)
if __name__=='__main__':make(sys.argv[1],sys.argv[2])

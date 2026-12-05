"""Add ground-to-ground return barrels, never ground-to-power stitches.

The anchor UUIDs are signal-layer transitions observed >1.35 mm from a GND
barrel on the unstitched pilot. Keep existing pair geometry. Only place where
both L2/L5 already have GND copper, the six-layer hole/copper corridor is
clear, and the new barrel is not a via-in-pad. Do not infer an SI signoff.
"""
import math,pcbnew as k
from clearance import Index,layers,pt

def add_returns(b,tracks,anchors,make_uuid):
    ix=Index(b);pads=list(b.GetPads());gnd=b.FindNet('GND');zs={l:[z for z in b.Zones() if z.IsOnLayer(l) and z.GetNetname()=='GND' and not z.GetIsRuleArea()] for l in (k.In1_Cu,k.In4_Cu)};added=[];logs=[]
    ground=[(p.GetPosition().x/1e6,p.GetPosition().y/1e6) for p in [*b.GetTracks(),*pads] if p.GetNetname()=='GND' and (isinstance(p,k.PCB_VIA) or isinstance(p,k.PAD) and p.GetAttribute()==k.PAD_ATTRIB_PTH)]
    # Deterministic local 50 um lattice; do not force an impossible candidate.
    cand=sorted((i*i+j*j,i,j) for i in range(-31,32) for j in range(-31,32) if i*i+j*j<=31*31)
    for u,n in anchors:
        t=tracks[u];assert isinstance(t,k.PCB_VIA) and t.GetNetname()==n,(u,n)
        p=t.GetPosition();a=(p.x/1e6,p.y/1e6);before=min(math.dist(a,g) for g in ground)
        if before<1.35:continue
        for _,i,j in cand:
            q=(a[0]+.05*i,a[1]+.05*j);dist=math.dist(a,q)
            if dist>=before-.15:break
            if any(math.dist(q,(x,y)) < radius+.15+.26 for x,y,radius in ix.holes):continue
            # Treat even same-net pads/tracks as obstacles: never drill body
            # copper already serving a signal, solderable land or a power trunk.
            if not all(ix.clear('__new_barrel__',l,.60,q,q,.25) for l in layers):continue
            if not all(any(z.HitTestFilledArea(l,pt((q[0]+dx,q[1]+dy))) for z in zones) for l,zones in zs.items() for dx,dy in [(0,0),(.32,0),(-.32,0),(0,.32),(0,-.32)]):continue
            v=k.PCB_VIA(b);v.SetPosition(pt(q));v.SetViaType(k.VIATYPE_THROUGH);v.SetWidth(k.FromMM(.60));v.SetDrill(k.FromMM(.30));v.SetNetCode(gnd.GetNetCode());v.SetUuid(make_uuid('return:'+u));v.SetFrontTentingMode(k.TENTING_MODE_TENTED);v.SetBackTentingMode(k.TENTING_MODE_TENTED);b.Add(v);ix.insert(v);added.append(v);ground.append(q);logs.append(['GND return',u,n,a,q,round(before,4),round(dist,4)]);break
    return added,logs

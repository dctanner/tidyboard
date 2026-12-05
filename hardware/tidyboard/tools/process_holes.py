#!/usr/bin/env python3
"""Export native expected hole identity; not evidence of actual CAM continuity."""
import json, sys, pcbnew as k
b=k.LoadBoard(sys.argv[1]);rows=[]
for p in [*b.GetPads(),*b.GetTracks()]:
    if isinstance(p,k.PCB_VIA): kind='via';ds=[p.GetDrillValue()]*2; label=p.m_Uuid.AsString()
    elif isinstance(p,k.PAD) and p.GetDrillSize().x:
        kind='NPTH' if p.GetAttribute()==k.PAD_ATTRIB_NPTH else 'PTH';ds=tuple(p.GetDrillSize());label=p.GetParentFootprint().GetReference()+'.'+p.GetNumber()
    else:continue
    pos=p.GetPosition();rows.append(dict(kind=kind,net=p.GetNetname(),id=label,x=pos.x/1e6,y=-pos.y/1e6,width=min(ds)/1e6,length=max(ds)/1e6))
print(json.dumps(sorted(rows,key=lambda r:(r['x'],r['y']))))

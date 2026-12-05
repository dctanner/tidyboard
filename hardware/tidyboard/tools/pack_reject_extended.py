#!/usr/bin/env python3
"""Negative control, deliberately NOT a shippable ECO. On a separate inspection
copy exercise whether under-mask inward 0.20 mm × 0.44 mm copper can simply
be extended on every contact of the original Argo escape. Must run normal DRC.
Never write the authoritative board. Rounded tip fits within a full square tip.
"""
import argparse,uuid
from pathlib import Path
import pcbnew as k
p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('new_output',type=Path);a=p.parse_args();assert a.input.resolve()!=a.new_output.resolve() and not a.new_output.exists();b=k.LoadBoard(str(a.input));count=0
for r in ('CN1','CN2'):
 f=b.FindFootprintByReference(r);assert f.GetValue()=='10164227-1004A1RLF';cy=f.GetPosition().y
 for pad in f.Pads():
    if not pad.GetNumber():continue
    v=pad.GetPosition();sgn=1 if cy>v.y else -1;t=k.PCB_TRACK(b);t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'tidy/not-for-release/toe/'+r+'/'+pad.GetNumber()))));t.SetLayer(k.B_Cu);t.SetStart(v);t.SetEnd(v+k.VECTOR2I(0,sgn*690000));t.SetWidth(200000);t.SetNetCode(pad.GetNetCode());b.Add(t);count+=1
assert count==200;assert k.SaveBoard(str(a.new_output),b)

"""LOCAL-ONLY optional exact CM5 STEP override for KiCad rendering. Never commit the output.
Pass the already fitted assembly, the private CM5R5 STEP, and another .kicad_pcb in
that project's directory. Keep the relative project libraries/mechanical directory.
"""
import argparse,hashlib
from pathlib import Path
import pcbnew as k
p=argparse.ArgumentParser(description=__doc__);p.add_argument('fitted',type=Path);p.add_argument('official_step',type=Path);p.add_argument('private_pcb',type=Path);a=p.parse_args();assert a.private_pcb.parent.resolve()==a.fitted.parent.resolve() and not a.private_pcb.exists()
assert hashlib.sha256(a.official_step.read_bytes()).hexdigest()=='6adc64e5f69b2799b65d56c94b3543bad136fa4191cadaba0aa0e49fa345598f';b=k.LoadBoard(str(a.fitted));f=b.FindFootprintByReference('MODULE1');stack=4 if all(b.FindFootprintByReference(r).GetValue()=='10164227-1004A1RLF' for r in ('CN1','CN2')) else 3;assert len(f.Models())==1 and f.Models()[0].m_Filename.endswith(f'CM5-stack{stack}-envelope.step');f.Models().clear();m=k.FP_3DMODEL();m.m_Filename=str(a.official_step.resolve());m.m_Offset=k.VECTOR3D(36.5,-3.5,stack);m.m_Rotation=k.VECTOR3D(0,0,-90);f.Add3DModel(m);assert k.SaveBoard(str(a.private_pcb),b)

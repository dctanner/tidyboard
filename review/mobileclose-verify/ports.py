"""Replay the joined carrier's full two-source/contact model on the actual split domains, NOT a voltage penalty overlay on historical results. Keep both live buck returns and AON in the physical post-shed state. Source file hash pinned for review."""
from pathlib import Path
import hashlib
P=Path(__file__).resolve();src=P.parent.parent/'pragmatic-fit/ports.py';assert hashlib.sha256(src.read_bytes()).hexdigest()=='7afd043d595f62d63e7d9a24520dc3937191a453e185bac89b76403272685aa2';s=src.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
rep('hardware/pragmatic-fit/tidyboard','hardware/mobileclose-verify/tidyboard');rep("refs='J611", "refs='R970 R971 J611");rep("{'HOST5_REG','BUCK_VIN','P0_BULK'}","{'HOST5_REG','BUCK_VIN','P0_BULK','CORE5_SRC','HOST5_SRC'}");rep('for pin in (8,9):',"for shunt in ['R970','R971']:r(shunt+'.1',shunt+'.4',.00510) # FEA: +2% hot including 1% initial, TCR, life/landing; no free Kelvin conduction.\n for pin in (8,9):");rep("[('no-assist',0),('steady'","[('no-assist',0),('motor-shed',0),('steady'");rep('if m:\n    for start,end,v in',"if phase!='no-assist':\n    for start,end,v in");rep("('R921.2','U510.9',.045),('U510.9','Q202.3',(m+.045)","('R921.2','U510.9',.045*bool(m)),('U510.9','Q202.3',(m+.045*bool(m))");rep('VFB_pair_V=hi,J530_V=src', 'VFB_pair_V=hi,source_differential_V=src-v(\'HOSTG\'),J530_V=src');exec(compile(s,str(src),'exec'))

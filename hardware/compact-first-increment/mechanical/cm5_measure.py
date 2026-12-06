"""Local-only measurement of the official eMMC CM5R5 STEP. Output goes to stdout.
Do not redistribute the source CAD or the per-solid intermediate. See FIT.md.
"""
from pathlib import Path
import sys,hashlib,json
from build123d import import_step
p=Path(sys.argv[1]);assert hashlib.sha256(p.read_bytes()).hexdigest()=='6adc64e5f69b2799b65d56c94b3543bad136fa4191cadaba0aa0e49fa345598f'
s=import_step(p);bb=s.bounding_box();assert abs(bb.size.X-55)<.01 and abs(bb.size.Y-40)<.01
boxes=[o.bounding_box() for o in s.solids()];assert len(boxes)==1076;print(json.dumps([[*b.min,*b.max] for b in boxes]))

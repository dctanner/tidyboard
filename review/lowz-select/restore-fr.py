"""Use original C911 as default, not an unqualified bin. Change only its native footprint record and the two guard library/instance files (no film polygons or zones overwritten). Rebuild source from frozen merged variant; assert pad IDs/nets unchanged."""
from pathlib import Path
import re,hashlib,sys,shutil
R=Path.cwd();H=Path(sys.argv[1]);old=R/'hardware/compact-bias';fn='tidyboard.kicad_pcb';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(H/fn)=='efb511f081635b09de58f5735d720c8c842d02eb030fec72c72623e100e7ce34' and sha(old/fn)=='3c86722b557f1884ef71759fcf28bfdc8a7883137e9f35340b10590256b0212a'
rx=re.compile(r'^\t\(footprint .*?^\t\)\n',re.M|re.S);record=lambda p:next(m[0] for m in rx.finditer(p.read_text()) if '(property "Reference" "C911"' in m[0]);a=record(old/fn);b=record(H/fn);assert 'Bias:RYHT_D10_L12_P5' in b and 'Capacitor_THT:CP_Radial_D10.0mm_P5.00mm' in a and re.findall(r'^\s*\(net [^)]+\)',a,re.M)==re.findall(r'^\s*\(net [^)]+\)',b,re.M);t=(H/fn).read_text();assert t.count(b)==1;(H/fn).write_text(t.replace(b,a));
for name in ['guard.kicad_sch','GuardSymbols.kicad_sym']:shutil.copyfile(old/name,H/name)
for name in ['Bias.pretty/RYHT_D10_L12_P5.kicad_mod','mechanical/Honor-RYHT25V1000UF10x12.step']:(H/name).unlink()
print(sha(H/fn))

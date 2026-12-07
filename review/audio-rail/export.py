"""Add terminals and domains to the signed hot-model sheet export. No repour, plots or native writes."""
from pathlib import Path
import gzip, hashlib, json, sys
R=Path.cwd(); sys.path.insert(0,str(R/'manufacturing/size25/power'))
import host_copper as hc
C=Path.home()/'.cache/audio-select-work/integrated'; W=Path(sys.argv[1]); B=C/'finalcam/src/hardware/audio-select/tidyboard.kicad_pcb'; SHA='0c8f214a5c20dbc04d50c2459432fb164d15920b0e75873a4daf230c68a58803'
assert B.read_bytes()==Path('hardware/audio-select/tidyboard.kicad_pcb').read_bytes() and hashlib.sha256(B.read_bytes()).hexdigest()==SHA
old=json.load(gzip.open(C/'mesh2/hot.gz')); assert old['sha256']==SHA
refs='CN1 CN2 U7 J103 J104 J105 U23 U24 U22 U14 LED1 U16 U800 U801 R12 R46 R53 R800 R915 U1000 U1001 U1002 U1003 U1004 U1005 R1000 R1001 R1002 R1003 R1006 R1007 R1008 R1009 C1000 C1001 C1002 C1003 C1004 C1007 C1008 C1009 C1010 C30 C77 C78 C81 C800 C801 C601'.split()
hc.export(B,W/'extra.gz',nets=['GND','+3V3','/Audio/MIC_2V5','SD_PWR'],terminal_refs=refs,all_occurrences=True)
new=json.load(gzip.open(W/'extra.gz')); assert new['sha256']==old['sha256']
for key,shapes in new['planes'].items():
 if key in old['planes']: assert old['planes'][key]==shapes,key
 else: old['planes'][key]=shapes
assert [v for v in new['vias'] if v[0]=='GND']==[v for v in old['vias'] if v[0]=='GND']
old['vias'] += [v for v in new['vias'] if v[0]!='GND']
for k,v in new['pins'].items():
 if k in old['pins']: assert old['pins'][k]==v,k
 old['pins'][k]=v
with gzip.open(W/'joint.gz','wt') as f:json.dump(old,f)
print('Native and common signed hot GND sheets/barrels identical; extracted additional supply and land terminals.')

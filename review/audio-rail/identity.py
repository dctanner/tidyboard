"""Fail on a mixed plot/board/mesh/worksheet. Only hashes and derived statistics go in Git."""
from pathlib import Path
import csv,gzip,hashlib,itertools,json,subprocess,xml.etree.ElementTree as ET
E=Path('review/audio-select/evidence'); C=Path.home()/'.cache/audio-select-work/integrated'; M=C/'mesh2';F=C/'finalcam'; H='0c8f214a5c20dbc04d50c2459432fb164d15920b0e75873a4daf230c68a58803'
load=lambda p:json.load(open(p));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert (F/'tool-version').read_text().strip()=='10.0.8' and (F/'identity').read_text().split()[0]==H
assert sha(F/'src/hardware/audio-select/tidyboard.kicad_pcb')==sha(Path('hardware/audio-select/tidyboard.kicad_pcb'))==H==load(E/'verification.json')['sha256']
subprocess.run(['git','diff','--exit-code','d227539ae3b73c71a19befdf14f5583d82ca22a0','--','hardware'],check=True,stdout=subprocess.DEVNULL)
reg,part=[json.load(gzip.open(E/(n+'.json.gz'))) for n in ('register','partitions')];assert reg==load(F/'register.json') and part==load(F/'partitions.json');films=reg['films_sha256'];assert len(films)==16 and {p.name:sha(p) for p in (F/'films').iterdir()}==films==part['film_sha256'] and reg['board_sha256']==H
assert sha(F/'pins.xml')=='50478866597d981b08af6aab5f7e09de9eb667356aa186239c739b975a4eb7c6'; pins={q.get('ref')+'.'+q.get('pin'):n.get('name') for n in ET.parse(F/'pins.xml').findall('.//nets/net') for q in n};names={tuple(p):q['labels'][0] for q in part['components'] for p in q['pins']};assert len(pins)==len(names)==1186 and len(part['components'])==350 and not part['padless_or_mislabelled_routes']
for k in ('CN1.42','CN1.43','CN1.39','U22.8','U1002.7','U1002.8','J105.10'):assert pins[k]==names[tuple(k.split('.'))]=='+3V3'
assert {k for k in pins if pins[k]=='+3V3' and k.startswith(('CN1.','CN2.'))}=={'CN1.39','CN1.42','CN1.43'}
for q in ('44','45'):assert pins['CN1.'+q]=='unconnected-(CN1-Pad'+q+')'
assert sha(Path.home()/'.cache/audio-system-work/cm5.pdf')=='47f4eada50a7e0cf4807ecb60a02774b9c151739e2d2b4df1c5315ac7ff21f92'
assert sha(M/'hot.gz')=='2f93bb32a250ed8b2baec8db644402df02fcc5d6e96954fde7b79bc6226e0e82'
for a,h in [('.12','93e7ed4d425c29b9b909e747c69acbb698d2c47c72558aa9563b43f52853c27c'),('.30','2fc3f1a2fcec037bfc4f8bed349c6820846bda616c6d0b2db3a905f8ae32dd28')]:
 f=M/('hot'+a+'.json');assert sha(f)==h;j=load(f);assert j['native_sha256']==H and len(j['rows'])==216
 assert {(r['mode'],r['CM5_A'],r['VCONN1_A'],r['loaded'],*r['flips']) for r in j['rows']}==set(itertools.product(('host','run','pulse'),(0.,2.95,5.),(.20,.211,.25),(0,1),range(2),range(2)))
 for cc in (.20,.211,.25):
  ref=load(E/'power.json')['results'][a]['host_worst_V_by_J611_CC_A'][str(cc)];grp=[r for r in j['rows'] if r['loaded'] and r['CM5_A']==2.95 and r['VCONN1_A']==cc];assert len(grp)==12 and all(min(r['contact_volts_lo'][k] for r in grp)==v for k,v in ref.items());assert (min(ref.values())>=4.75)==(cc!=.25)
print('Pinned 0c8f214a, 16 identical signed films/drills/job, 1186 pins, both signed 216-row 5V controls intact.')

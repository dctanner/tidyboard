"""Replay the deterministic native finishing edits starting at the committed closed
size checkpoint; verify every intermediate SHA. For full placement search, use east.py.
Never overwrite the input project. K10, cwd repository root. Scratch is a complete
project so local custom-rule fill matches. Geometry/film/ERC/model/power must be
rerun on ANY other hash, not retagged. Disk-backed scratch output only.
"""
import hashlib,json,shutil,subprocess,sys,uuid,os
from pathlib import Path
import pcbnew as k
base=Path('hardware/size25-six');dst=Path(sys.argv[1]);assert not dst.exists();shutil.copytree(base,dst);P=dst/'tidyboard.kicad_pcb';P.write_bytes(subprocess.check_output(['git','show','8fe692c557da1f98950a71f683d4a4ec8464986f:hardware/size25-six/tidyboard.kicad_pcb']));sha=lambda:hashlib.sha256(P.read_bytes()).hexdigest();load=lambda nm:json.load(open(base/(nm+'.json')));xy=lambda p:k.VECTOR2I(*[round(x*1e6)for x in p]);
def store(b,target):
 k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(P),b);assert sha()==target,(sha(),target);print('matched',target)
f=load('feed');assert sha()==f['src'];b=k.LoadBoard(str(P));z,=[z for z in b.Zones() if z.m_Uuid.AsString()==f['zone']];o=z.Outline();assert [list(o.CVertex(i)) for i in range(o.FullPointCount())]==f['old_nm'];
for i,p in enumerate(f['new_nm']):o.SetVertex(i,k.VECTOR2I(*p))
store(b,f['result']);d=load('crossfeed');assert sha()==d['input'];b=k.LoadBoard(str(P));l,w,path=d['layer'],d['width'],d['path'];
for a,c in zip(path,path[1:]):
 t=k.PCB_TRACK(b);t.SetNet(b.FindNet('+5V'));t.SetLayer(l);t.SetWidth(round(w*1e6));t.SetStart(xy(a));t.SetEnd(xy(c));t.SetUuid(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,str(('six crossfeed',l,w,tuple(a),tuple(c)))))));b.Add(t);t.SetNet(b.FindNet('+5V'))
store(b,d['result'])
for n in [1,2]:
 d=load('timing-stage'+str(n));assert sha()==d['source'];b=k.LoadBoard(str(P));tr={t.m_Uuid.AsString():t for t in b.GetTracks()};
 for row in d['joints']:
  a,c=xy(row['original_xy']),xy(row['updated_xy']);
  for u in row['uuids']:
   t=tr[u];assert t.GetNetname()==row['net'] and t.GetLayer()==row['layer'];
   if t.GetStart()==a:t.SetStart(c)
   else:assert t.GetEnd()==a;t.SetEnd(c)
 store(b,d['output'])

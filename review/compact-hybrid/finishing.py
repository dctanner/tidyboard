"""Use a single explicit mask cut per continuous PGND thermal land; keep its pin partitions, copper and split stencil unmodified. Raise only the remote main divider within 5.25 V ceiling, independently of cable boost. Update fitted selections and positions from the actual native."""
from pathlib import Path
import sys,re,csv
import pcbnew as k
H=Path(sys.argv[1]);B=H/'tidyboard.kicad_pcb';b=k.LoadBoard(str(B));f=b.FindFootprintByReference('U500');L=k.B_Mask;foot=H/'CompactPower.pretty/RDG0025A.kicad_mod';raw=foot.read_text();mask='';
for pair,ly in [((21,22),-1.92),((24,25),1.92)]:
 pp=[f.FindPadByNumber(str(i)) for i in pair];p0,p1=[p.GetPosition()for p in pp];
 for i,p in zip(pair,pp):
  ls=p.GetLayerSet();ls.RemoveLayer(L);p.SetLayerSet(ls);raw,count=re.subn(r'(\(pad "'+str(i)+r'" smd rect [^\n]*?\(layers "F.Cu") "F.Mask"\)\)',r'\1))',raw,count=1);assert count==1
 z=k.PAD(f);z.SetAttribute(k.PAD_ATTRIB_SMD);z.SetShape(k.PAD_SHAPE_RECT);z.SetNumber('');z.SetSize(k.VECTOR2I(2400000,2520000));z.SetPosition(k.VECTOR2I((p0.x+p1.x)//2,(p0.y+p1.y)//2));ms=k.LSET();ms.AddLayer(L);z.SetLayerSet(ms);f.Add(z);mask+=f'(pad "" smd rect(at 0 {ly})(size 2.4 2.52)(layers "F.Mask"))'
foot.write_text(raw.replace('(model ',mask+'(model ',1));r=b.FindFootprintByReference('R500');r.SetValue('13.8k 0.05%');k.SaveBoard(str(B),b)
for s in ['rail5.kicad_sch','CompactPower.kicad_sym']:
 p=H/s;t=p.read_text();assert '13.7k' in t;p.write_text(t.replace('13.7k','13.8k').replace('5.067 V','5.100 V'))
f=H/'delta-parts.csv';rows=list(csv.DictReader(f.open()));
for row in rows:
 r=row['ref'];fp=b.FindFootprintByReference(r);x,y=fp.GetPosition();row.update(x_mm=x/1e6,y_mm=y/1e6,value=fp.GetValue());
 if r=='R500':row['mpn']='RG1005P-1382-W-T5'
with f.open('w') as out:w=csv.DictWriter(out,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)

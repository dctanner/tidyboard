"""Last isolated step from 5a57077: recover actual area by redimensioning only the pre-switch damped HS bank. Reuse R530 and original source/ground launches."""
from pathlib import Path
import csv,os,hashlib,subprocess,tempfile,sys
from shutil import copyfile
import pcbnew as k
D=Path(__file__).resolve().parent;R=D.parents[1];H=R/'hardware/compact-power'; old='5a57077';sha=lambda d:hashlib.sha256(d).hexdigest();fn=lambda n:subprocess.check_output(['git','show',old+':hardware/compact-power/'+n],cwd=R);n='tidyboard.kicad_pcb';raw=fn(n);assert sha(raw)=='eb333082f815e7199b53b7a3eb2b0c6a969e2b14a8672de972b5c1aad702c5ac';
tmp=tempfile.TemporaryDirectory();bp=Path(tmp.name)/n;bp.write_bytes(raw)
for suffix in ('.kicad_pro','.kicad_dru'):bp.with_suffix(suffix).write_bytes(fn('tidyboard'+suffix))
b=k.LoadBoard(str(bp));sys.path.insert(0,str(R/'hardware/tidyboard/tools'));from clearance import Index,box,pt
xy=lambda p:(p.x/1e6,p.y/1e6)
oldfp=b.FindFootprintByReference('C530');origin=oldfp.GetPosition();path=oldfp.GetPath();group=oldfp.GetParentGroup();oldpoints=[oldfp.FindPadByNumber(z).GetPosition()for z in ['1','2']];grpname=group.GetName() if group else ''
if group:group.RemoveItem(oldfp)
b.Remove(oldfp);f=k.FootprintLoad(str(Path(os.environ['KICAD10_FOOTPRINT_DIR'])/'Capacitor_SMD.pretty'),'C_1210_3225Metric');b.Add(f);f.SetFPID(k.LIB_ID('Capacitor_SMD','C_1210_3225Metric'));f.SetReference('C530');f.SetValue('100u 10V X5R');f.SetPath(path);f.SetPosition(origin);f.SetOrientationDegrees(180);f.Reference().SetVisible(False)
if group:group.AddItem(f)
# Place on collision-free copper close to both original electrodes; same signal side.
for j,n0 in enumerate(['P0_BULK','GND'],1):
 p=f.FindPadByNumber(str(j));p.SetNet(b.FindNet(n0));p.SetPinFunction(str(j));p.SetPinType('passive')
b.Remove(f);ix=Index(b);b.Add(f);others=[q.GetCourtyard(k.F_Cu).BBox()for q in b.GetFootprints()if q.GetReference()!='C530' and q.GetLayer()==k.F_Cu and q.GetCourtyard(k.F_Cu).OutlineCount()];
for _,dx,dy in sorted((i*i+j*j,i,j)for i in range(-24,25)for j in range(-24,25)):
 f.SetPosition(pt((origin.x/1e6+dx*.2,origin.y/1e6+dy*.2)));cy=f.GetCourtyard(k.F_Cu).BBox();cy.Inflate(k.FromMM(.09));ok=not any(cy.Intersects(y)for y in others)
 for p in f.Pads():
  sh=p.GetEffectiveShape(k.F_Cu);bb=sh.BBox();bb.Inflate(k.FromMM(.22))
  for i,j in box(bb.GetLeft()/1e6,bb.GetTop()/1e6,bb.GetRight()/1e6,bb.GetBottom()/1e6):
   if any(net!=p.GetNetname() and sh.Collide(oth,220000)for net,oth in ix.tiles[k.F_Cu,i,j]):ok=False;break
 if ok:break
else:raise RuntimeError('C530 no fit')
origin=f.GetPosition()
for p in f.Pads():ix.insert(p)
for j,n0 in enumerate(['P0_BULK','GND'],1):
 p=f.FindPadByNumber(str(j));pts=ix.path(n0,k.F_Cu,.40,xy(p.GetPosition()),xy(oldpoints[j-1]),.16,5)
 for a,c in zip(pts,pts[1:]):
  t=k.PCB_TRACK(b);t.SetLayer(k.F_Cu);t.SetWidth(k.FromMM(.40));t.SetStart(pt(a));t.SetEnd(pt(c));t.SetNet(b.FindNet(n0));b.Add(t);ix.insert(t)
b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(H/n),b);(H/'tidyboard.kicad_pro').write_bytes(fn('tidyboard.kicad_pro'))
for file in ['usb-argo.kicad_sch','usb-argo.kicad_sym']:
 s=fn(file).decode().replace('220u 10V 10TPB220ML','100u 10V X5R').replace('Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D','Capacitor_SMD:C_1210_3225Metric');i=s.index('(symbol "C530_1_1"');j=s.index('(symbol ',i+12);s=s[:i]+s[i:j].replace('(name "+"','(name "1"').replace('(name "−"','(name "2"')+s[j:];(H/file).write_text(s)
with (H/'delta-parts.csv').open('w')as h:
 rows=list(csv.reader(fn('delta-parts.csv').decode().splitlines()));wr=csv.writer(h);wr.writerows(rows);wr.writerow(['C530','GRM32ER61A107ME20L','100u 10V X5R','Capacitor_SMD:C_1210_3225Metric',origin.x/1e6,origin.y/1e6,'F',180]);

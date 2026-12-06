"""Final additive ECO: run only on a new already modes-on-monitor copy. Route with the reviewed ledger (mm). Refuse rerun."""
from pathlib import Path
import sys,json
import pcbnew as k
D=Path(__file__).resolve().parent;import seam_copper as copper
H=Path(sys.argv[1]);B=H/'tidyboard.kicad_pcb';b=k.LoadBoard(str(B));assert b.FindFootprintByReference('R935').GetValue()=='25.5k 0.1%'
# Practical cut-tape MPNs; 10 and 5 mOhm are in the SAME T1.19 land range. Update every linked field.
repl=[('25.5k 0.1%','26.1k 0.1%'),('RT0603BRD0725K5L','RT0603BRD0726K1L'),('WSK2512R0100BEA','WSK2512R0100FEA'),('10m 0.1% 35ppm/K','10m 1% 35ppm/K'),('WSK25125L000DEA','WSK25125L000FEA')]
for p in [*H.glob('*.kicad_sch'),*H.glob('*.kicad_sym'),H/'delta-bom.csv',H/'population.csv']:
 s=p.read_text();out=s
 for a,z in repl:out=out.replace(a,z)
 if out!=s:p.write_text(out)
for r in ['R930','R935','R970','R971']:
 f=b.FindFootprintByReference(r);old=f.GetValue();new=dict(repl)[old];f.SetValue(new)
 for g in f.GetFields():
  if g.GetText() in dict(repl):g.SetText(dict(repl)[g.GetText()])
for n,row in json.loads((D/'joins.json').read_text()):copper.insert(b,n,row)
for z in b.Zones():z.UnFill()
k.ZONE_FILLER(b).Fill(b.Zones());k.SaveBoard(str(B),b)

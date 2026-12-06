"""Regenerate full native population/position receipt; no RFQs or sourcing actions."""
from pathlib import Path
import csv,pcbnew as k
R=Path(__file__).resolve().parents[2];D=R/'hardware/pragmatic-fit';b=k.LoadBoard(str(D/'tidyboard.kicad_pcb')); read=lambda p:list(csv.DictReader(p.open()));old={r['ref']:r for r in read(R/'review/harness-fuse/bom/bom-per-ref.csv')};delta={r['reference']:r for r in read(D/'delta-bom.csv')};rows=[]
for f in b.GetFootprints():
 r=f.GetReference();
 if r in ('U635','C635','C636','C637','C638','C639','C640','C641','R635','R636','R637'):delta[r]={'MPN':{'R635':'RG1005N-433-W-T5','R636':'RG1005N-103-W-T5','R637':'RC0402FR-0713KL'}.get(r,f.GetValue())}
 if r in ('H1','H2','H3','H4','MODULE1'):continue # non-population geometric/support features
 v=old.get(r,{});z=delta.get(r,{});rows.append([r,z['MPN'] if z else v['candidate_mpn'],f.GetValue(),v.get('population','fit'),'added' if not v else 'replaced' if z else 'retained',f.GetFPIDAsString(),f.GetPosition().x/1e6,f.GetPosition().y/1e6,f.GetOrientationDegrees(),'F' if f.GetLayer()==k.F_Cu else 'B'])
assert sum(p[3]=='fit' for p in rows)==281;assert set(old)-{r[0] for r in rows}=={'TP902','TP510'}
with (D/'population.csv').open('w') as f:
 w=csv.writer(f,lineterminator='\n');w.writerow(['ref','candidate_mpn','native_value','population','change','footprint','x_mm','y_mm','rotation_deg','side']);w.writerows(sorted(rows))

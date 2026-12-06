"""Expected identities from frozen ACTIVE BOM/net contract + named relay pin permutation ONLY."""
from pathlib import Path
import sys,csv
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'manufacturing/size25'));from population import pins,HARNESS,board_sha
p=ROOT/'hardware/size25-six/tidyboard.kicad_pcb';assert board_sha(p)==HARNESS;rows=pins(p);m={'A1':'1','A2':'2','12':'3','11':'4','14':'5'};seen={}
for r in rows:
 if r['assembled_ref']=='K301':r['pad']=m[r['pad']];seen[r['pad']]=r['assembled_pcb_net']
assert seen=={'1':'/battery/COIL','2':'GND','3':'/battery/RUN','4':'/battery/HARNESS_FUSED_POS','5':'/battery/CHARGE_BAT'};w=csv.DictWriter(sys.stdout,rows[0]);w.writeheader();w.writerows(rows)

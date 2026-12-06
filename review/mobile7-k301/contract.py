"""Independent baseline population/pads and selective engineering BOM; never update an active allowlist."""
import csv,sys
from pathlib import Path
R=Path(__file__).resolve().parents[2]
if sys.argv[1]=='pins':
    sys.path.insert(0,str(R/'manufacturing/size25'));from population import pins,HARNESS,board_sha
    b=R/'hardware/size25-six/tidyboard.kicad_pcb';assert board_sha(b)==HARNESS
    rows=pins(b);m={'A1':'1','A2':'5','11':'2','12':'4','14':'3'}
    for r in rows:
        if r['assembled_ref']=='K301': r['pad']=m[r['pad']]
elif sys.argv[1]=='bom':
    rows=list(csv.DictReader((R/'review/harness-fuse/bom/selections.csv').open()))
    for r in rows:
        if r['ref']=='K301':r.update(cad_value='G6RN-1 DC12',footprint='RelayMobile:G6RN-1',manufacturer='Omron',mpn='G6RN-1-DC12',basis='Nonpromoted mobile engineering trial. Omron J182-E1-04; Findchips G6RN1DC12-OMR-0.',lcsc='',needs='Reject hot mixed-load NC endurance, NO nearly-dry transfers, inrush/fault coordination not closed.')
        if r['ref']=='R301':r.update(cad_value='160 Ω / 0.5 W',manufacturer='Vishay',mpn='CRCW2010160RFKEFHP',basis='Nonpromoted 2010 HP family, Vishay doc 20043. Exact supplier stock unconfirmed.',lcsc='',needs='Hot winding pickup/hold/dropout under actual adapter, resistor derating and single fault.')
else:raise SystemExit('expected pins or bom')
w=csv.DictWriter(sys.stdout,rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)

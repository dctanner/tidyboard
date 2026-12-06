"""Quarantined trial BOM only; do not change active harness or active population."""
import csv,sys
from pathlib import Path
r=Path(__file__).resolve().parents[2];rows=list(csv.DictReader((r/'review/harness-fuse/bom/selections.csv').open()));
for s in rows:
 if s['ref']=='K301':s.update(cad_value='V23086-C1001-A403',footprint='RelayStudy:TE_1393280-6',manufacturer='TE Connectivity',mpn='1393280-6',basis='NONPROMOTED trial; TME V23086C1001A403',lcsc='',needs='NO minimum switching and hot NC/mixed-load endurance gate; not a production substitute.')
 if s['ref']=='R301':s.update(cad_value='68 Ω / 0.5 W',manufacturer='Vishay',mpn='CRCW201068R0FKEFHP',basis='NONPROMOTED trial; TME CRCW201068R0FKEFHP',lcsc='',needs='Exact 2010-HP nominal 1W; 0.5W design budget only with hot mounted derating, confirm supply availability.')
w=csv.DictWriter(sys.stdout,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)

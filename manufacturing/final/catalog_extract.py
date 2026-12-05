#!/usr/bin/env python3
"""Rebuild ONLY the selected C-code factual records from local Bouni/JLC offline snapshot. No upload or fuzzy MPN match."""
import argparse,csv,sqlite3
from pathlib import Path
H=Path(__file__).resolve().parent

def extract(db,selections,out):
    conn=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True);conn.row_factory=sqlite3.Row
    with selections.open() as f: requests={r['lcsc']:r['mpn'] for r in csv.DictReader(f) if r['lcsc']}
    rows=[]
    for code,part in sorted(requests.items()):
        rr=conn.execute('select * from parts where "LCSC Part" match ? and "LCSC Part"=?',('"'+code+'"',code)).fetchall()
        if len(rr)!=1 or rr[0]['MFR.Part'].casefold()!=part.casefold():raise ValueError((code,part,'no unique exact MPN match'))
        rows.append(dict(rr[0]))
    with out.open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
    print(len(rows),'matched distinct C-codes');conn.close()
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('database',type=Path);a.add_argument('--selections',type=Path,default=H/'selections.csv');a.add_argument('--out',type=Path,required=True);p=a.parse_args();extract(p.database,p.selections,p.out)

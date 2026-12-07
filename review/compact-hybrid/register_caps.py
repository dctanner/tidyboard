"""One-shot native process change, authorized solely by this board's plotted lands and both drills; no copper geometry or net changes."""
import hashlib,json,re,sys
from pathlib import Path
src,reg=map(Path,sys.argv[1:]);raw=src.read_bytes();d=json.loads(reg.read_bytes());assert hashlib.sha256(raw).hexdigest()==d['board_sha256'];rows={r['id'].encode():r for r in d['mismatches']};seen=set();marks=b'\t\t(capping yes)\n\t\t(filling yes)\n';assert rows

def apply(m):
 b=m.group();uid=re.search(rb'\(uuid "([^"]+)"\)',b)[1]
 if uid not in rows:return b
 r=rows[uid];assert uid not in seen and (marks in b)==r['filled']==r['capped']!=r['in_plotted_land'];seen.add(uid);assert b.count(b'\t\t(net ')==1
 return b.replace(marks,b'') if not r['in_plotted_land'] else b.replace(b'\t\t(net ',marks+b'\t\t(net ')
new=re.sub(rb'^\t\(via\n.*?^\t\)',apply,raw,flags=re.M|re.S);assert seen==set(rows) and raw.replace(marks,b'')==new.replace(marks,b'');src.write_bytes(new);print(len(rows),'reconciled;',sum(r['in_plotted_land'] for r in rows.values()),'set',sum(not r['in_plotted_land'] for r in rows.values()),'cleared')

"""One-time, source-digest-locked process ECO. Never changes copper, drills, nets,
positions, stack or zones. Identical bytes outside selected via blocks; strip
both process tokens and demand byte-identical files. Reject changed inputs.
Usage: register_caps.py source-95.kicad_pcb source-cap-discrepancies.json new.kicad_pcb
"""
from pathlib import Path
import sys,json,re,hashlib
src,reg,out=map(Path,sys.argv[1:4]);raw=src.read_bytes();d=json.loads(reg.read_bytes());assert hashlib.sha256(raw).hexdigest()==d['board_sha256']=='fbd0edff29ff84df048e195896759bacdf104efb5496d109352a01a118b0d4b0';rows={s['id'].encode():s for s in d['mismatches']};assert len(rows)==37;seen=set();marks=b'\t\t(capping yes)\n\t\t(filling yes)\n';blocks=rb'^\t\(via\n.*?^\t\)'
def apply(m):
    b=m.group();uid=re.search(rb'\(uuid "([^"]+)"\)',b)[1]
    if uid not in rows:return b
    r=rows[uid];assert uid not in seen;seen.add(uid);assert (marks in b)==r['filled']==r['capped']!=r['in_plotted_land'];assert b.count(b'\t\t(net ')==1
    return b.replace(marks,b'') if not r['in_plotted_land'] else b.replace(b'\t\t(net ',marks+b'\t\t(net ')
new=re.sub(blocks,apply,raw,flags=re.M|re.S);assert set(rows)==seen and raw.replace(marks,b'')==new.replace(marks,b'');assert not out.exists();out.write_bytes(new);print('29 newly capped in-land vias; 8 no-longer-in-land caps removed; source',d['board_sha256'],'result',hashlib.sha256(new).hexdigest())

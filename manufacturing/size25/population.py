"""Two explicit electrical populations. Only this reviewed board gets the fuse ECO delta."""
from pathlib import Path
import csv,hashlib,collections,json,sys
ROOT=Path(__file__).resolve().parents[2]
HARNESS='fc8a07c546285d876cad1a3d0f1eba0ed5c3009cfdfbfa03d3549a4eac1c081a'
NAME='/battery/HARNESS_FUSED_POS'
def board_sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def pins(board):
    with (ROOT/'hardware/tidyboard/checks/all-pins.csv').open() as f:rows=list(csv.DictReader(f))
    if board_sha(board)==HARNESS:
        old={'/battery/RAW_POS','/battery/FUSED_POS'}
        assert {(r['assembled_ref'],r['pad']) for r in rows if r['assembled_pcb_net'] in old}=={('F201','1'),('F201','2'),('J201','2'),('K301','11'),('R209','1'),('R210','1')}
        rows=[r for r in rows if r['assembled_ref']!='F201']
        for r in rows:
            if r['assembled_pcb_net'] in old:r['assembled_pcb_net']=NAME
    return rows
def partitions(exp):
    grouped=collections.defaultdict(list)
    for p,n in exp.items():grouped[n].append(list(p))
    return sorted([dict(pins=sorted(p),labels=[n]) for n,p in grouped.items()],key=lambda d:d['pins'])
if __name__=='__main__':
    rows=pins(sys.argv[1]);w=csv.DictWriter(sys.stdout,rows[0]);w.writeheader();w.writerows(rows)

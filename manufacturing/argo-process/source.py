#!/usr/bin/env python3
"""Read the native board (KiCad 10 pcbnew); no SaveBoard, no geometry edits."""
import collections, json, sys, hashlib
from pathlib import Path
import pcbnew as p

path=Path(sys.argv[1]); board=p.LoadBoard(str(path.resolve()))
layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.B_Cu]
widths=[collections.Counter() for _ in layers]; vias=collections.Counter(); routes={}; zones=[]
for t in board.GetTracks():
    if isinstance(t,p.PCB_VIA):
        vias[f'{p.ToMM(t.GetWidth(p.F_Cu)):.4f}/{p.ToMM(t.GetDrillValue()):.4f}']+=1
        continue
    layer=layers.index(t.GetLayer()); width=f'{p.ToMM(t.GetWidth()):.4f}'; widths[layer][width]+=1
    n=t.GetNetname(); key=f'L{layer+1}:{width}'
    if n.endswith(('_P','_N')):
        routes.setdefault(n,collections.Counter())[key]+=p.ToMM(t.GetLength())
for z in board.Zones():
    zones.append([board.GetLayerName(z.GetLayer()),z.GetNetname()])
print(json.dumps(dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),copper_layers=board.GetCopperLayerCount(),
    explicit_stackup='(stackup' in path.read_text(),width_population=widths,via_pad_drill_mm=vias,zones=zones,
    pair_segments_total_mm={n:{k:round(v,4) for k,v in row.items()} for n,row in sorted(routes.items())}),sort_keys=True,indent=2))

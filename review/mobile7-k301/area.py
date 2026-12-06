"""Matched variant: signed top/all-film delta around union of BOTH transfer sites. Conservative unmodeled candidate body inside drawn tolerance yard."""
import sys,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parents[1];sys.path.insert(0,str(D/'k301-selection'))
from free_delta import flip,budget,shape,files,read_x2,ExcellonFile,MM,largest_rect
from shapely import Polygon,union_all
import pcbnew as k
source,trial,pcb=map(Path,sys.argv[1:]);oldboard=D.parent/'hardware/size25-six/tidyboard.kicad_pcb';data=json.loads((D/'space-budget/current/map.json').read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
b=k.LoadBoard(str(pcb));base=k.LoadBoard(str(oldboard));f=b.FindFootprintByReference('K301');assert f.GetValue()=='G6RN-1 DC12'
for q in b.GetFootprints():
    v=base.FindFootprintByReference(q.GetReference()); assert v
    if q.GetReference()!='K301': assert q.GetPosition()==v.GetPosition() and q.GetLayer()==v.GetLayer() and q.GetOrientationDegrees()==v.GetOrientationDegrees() and q.GetFPIDAsString()==v.GetFPIDAsString()
s0={r:flip(union_all([Polygon(rings[0],rings[1:]) for rings in v['rings']])) for r,v in data['parts'].items()};s1=dict(s0);s1['K301']=flip(budget.shape(f.GetCourtyard(k.F_CrtYd))); refs=['K301','R301','D301'];groups=[union_all([s[r] for r in refs]) for s in (s0,s1)];win=union_all(groups);near=win.buffer(1);free={'top':[],'through':[]}
for board,gate,sites in ((oldboard,source,s0),(pcb,trial,s1)):
    reg=json.loads((gate/'register.json').read_text()); film=gate/'films';assert reg['board_sha256']==sha(board) and reg['films_sha256']=={f.name:sha(f) for f in film.iterdir()};obs={k:[] for k in free}
    for r,g in sites.items():
        if near.intersects(g):
            obs['through'].append(g)
            if data['parts'][r]['side']=='top':obs['top'].append(g)
    def add(pr,top):
        g=shape(pr)
        if near.intersects(g):
            c=g.intersection(near);obs['through'].append(c)
            if top:obs['top'].append(c)
    for t in ('PTH','NPTH'):
        for o in ExcellonFile.open(next(film.glob('*-'+t+'.drl'))).objects:
            for pr in o.to_primitives(MM):add(pr,True)
    for ext in files(film):
        for o,_ in read_x2(next(film.glob('*.'+ext))):
            for pr in o.to_primitives(MM):add(pr,ext=='gtl')
    for key in free:free[key].append(win.difference(union_all(obs[key]).buffer(.25)))
report={'board':[sha(oldboard),sha(pcb)],'scope':'Old registered courtyards + fitted model; G6RN datasheet tolerance envelope within native trial courtyard, NO registered model. Same laminate. Halo 0.25 mm.', 'relay_mm2':[s0['K301'].area,s1['K301'].area], 'transfer_mm2':[g.area for g in groups], 'old_only_mm2':groups[0].difference(groups[1]).area,'new_only_mm2':groups[1].difference(groups[0]).area,'fixed_window_mm2':win.area,'selected_gain_mm2':0,'outline_gain_mm2':0}
for k,(old,new) in free.items():report[k]={'newly_clear_mm2':new.difference(old).area,'newly_blocked_mm2':old.difference(new).area,'net_clear_delta_mm2':new.area-old.area,'largest_newly_clear_grid_rectangle':largest_rect(new.difference(old))}
print(json.dumps(report,indent=2))

#!/usr/bin/env python3
"""Compare native finished-hole design nominals to primary drawings, including unnumbered pegs.
Nominal CAD targets are not delivered dimensions: supplier finished/plating tolerances still apply.
"""
import argparse, csv, math
from pathlib import Path
import pcbnew as K
H=Path(__file__).resolve().parent

def inspect(board,out):
    b=K.LoadBoard(str(board)); rows=[]
    def report(ref,p,w,l,source,kind):
        actual=sorted([p.GetDrillSize().x/1e6,p.GetDrillSize().y/1e6]);loc=p.GetPosition(); rows.append(dict(ref=ref,pad=p.GetNumber() or '(mechanical)',pcb_x_mm=f'{loc.x/1e6:.5f}',pcb_y_mm=f'{loc.y/1e6:.5f}',current_hole_short_mm=actual[0],current_hole_long_mm=actual[1],drawing_hole_short_mm=w,drawing_hole_long_mm=l,drawing_type=kind,source=source,result='at/above drawing target; check tolerance and annulus' if actual[0]>=w-.00001 and actual[1]>=l-.00001 else 'undersized vs drawing; hold'))
        row=rows[-1];row.update(finished_tool_tolerance_mm='',drawing_max_short_mm='',drawing_max_long_mm='')
        if ref=='J201':
            # Manufacturer's UNILATERAL range applies to finished hole after plating.
            # Test both axes at both ends of a symmetric specified shop capability.
            tol=.05;maxima=(round(w+.10,3),round(l+.10,3));row.update(finished_tool_tolerance_mm=tol,drawing_max_short_mm=maxima[0],drawing_max_long_mm=maxima[1]);ok=all(a-tol>=lo-1e-7 and a+tol<=hi+1e-7 for a,lo,hi in zip(actual,(w,l),maxima));row['result']='inside bilateral finished-tool window; fab gauge/registration required' if ok else 'HOLD: finished-hole window exceeds drawing bounds'
    for ref in 'Q101 Q102 Q201 Q202 Q301'.split():
        pads=list(b.FindFootprintByReference(ref).Pads());assert len(pads)==3
        for p in pads:report(ref,p,1.20,1.20,'TI KCS0003B example board layout','example nominal')
    pads=list(b.FindFootprintByReference('J201').Pads());assert len(pads)==4
    for p in pads:
        if p.GetNumber():report('J201',p,2.90,2.90,'AMASS XT60PW-M30.G.Y.T 2025V0','minimum (0/+0.10)')
        else:report('J201',p,.80,1.90,'AMASS XT60PW-M30.G.Y.T 2025V0','minimum (0/+0.10)')
    with out.open('w',newline='') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
    failures=[r for r in rows if 'undersized' in r['result'] or 'HOLD' in r['result']];print(len(failures),'of',len(rows),'holes outside drawing windows');
    if failures:raise ValueError('hole tool outside drawing window: '+', '.join(r['ref']+'.'+r['pad'] for r in failures))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--board',type=Path,default=H.parents[1]/'hardware/tidyboard/tidyboard.kicad_pcb');a.add_argument('--out',type=Path,default=H/'data/hole-review.csv');p=a.parse_args();inspect(p.board,p.out)

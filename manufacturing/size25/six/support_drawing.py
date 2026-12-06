"""Author a review SVG of native board, service mouths and actual case lip datums.
Not the fitted render or a scale stencil. Source dimensions in board XY down.
"""
import sys,json,html
from pathlib import Path
import pcbnew as k
J,B,OUT=map(Path,sys.argv[1:4]);j=json.load(open(J));b=k.LoadBoard(str(B));x,y,X,Y=j['board_bounds_mm'];f={p.GetReference():p for p in b.GetFootprints()};S=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="88 90 109 118"><rect x="88" y="90" width="109" height="118" fill="#131a20"/>',f'<rect x="{x}" y="{y}" width="{X-x}" height="{Y-y}" rx="2.5" fill="#24523f" stroke="#ddd" stroke-width=".22"/>'];
for name in ['J530','J610','J611','J201','HDMI1','K301','F201','U510','U500','U101','U905','J401','MODULE1']:
 p=f[name];bb=p.GetBoundingBox(False,False);l,t,r,d=[v/1e6 for v in (bb.GetLeft(),bb.GetTop(),bb.GetRight(),bb.GetBottom())];isback=p.IsFlipped();col='#e8ab74' if isback else '#bce6cf';dash='stroke-dasharray=".8 .5"' if isback else '';S.append(f'<rect x="{l}" y="{t}" width="{r-l}" height="{d-t}" fill="none" stroke="{col}" stroke-width=".21" {dash}/><text x="{(l+r)/2}" y="{(t+d)/2}" text-anchor="middle" font-family="sans-serif" font-size="1.45" fill="{col}">{name}</text>')
for s in j['shoes']:
 a,b,c,d,_,_=s['boxes_xyxyzz_mm'][0];S.append(f'<rect x="{a}" y="{b}" width="{c-a}" height="{d-b}" fill="#febd36" stroke="#fdf7e7" stroke-width=".18"/>');
for r in ('H1','H2','H3','H4'):
 p=f[r].GetPosition();S.append(f'<circle cx="{p.x/1e6}" cy="{p.y/1e6}" r="1.6" fill="#161b1f" stroke="#b0bac0" stroke-width=".2"/>')
S+=['<text x="142.4" y="94" text-anchor="middle" font-size="2.4" font-family="sans-serif" fill="white">91.7 × 98.7 | split enclosure supports | inspection only</text>','<text x="142.4" y="204" text-anchor="middle" font-size="1.7" font-family="sans-serif" fill="white">Amber: six lid/base pairs. Dashed: underside envelopes. Black: four native M3 holes.</text>','</svg>'];OUT.write_text('\n'.join(S)+'\n')

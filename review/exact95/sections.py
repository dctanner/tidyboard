"""Sample actual plotted positive-member paths on both outer faces. Length-weighted geometry,
not measured impedance. Only equal-width paired regions near the stated pitch are counted;
GND side distance is nearest edge, NOT proof of symmetry, impedance or a continuous reference.
Run from repo root with the same CAM Python used for recheck.sh.
"""
from pathlib import Path
import sys, math, json, hashlib
import numpy as np
import shapely
from shapely import union_all
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'manufacturing/si'))
from artwork import layer

def sample(folder):
    rows=[]
    for ext in ('gtl','gbl'):
        metal,_,lines=layer(folder,ext)
        for family,w,pitch in [('USB30_D',.160,.325),('USB2',.138,.294),('HDMI0_TX0',.109,.261)]:
            mate=union_all([s for s,mw in lines[family+'_N'] if abs(mw-w)<.00001]); out=np.zeros(4)
            for s,width in lines[family+'_P']:
                if abs(width-w)>.00001 or not s.length:continue
                N=math.ceil(s.length/.1); dl=s.length/N; pts=shapely.line_interpolate_point(s,(np.arange(N)+.5)*dl)
                matched=abs(shapely.distance(pts,mate)-pitch)<=.015
                gap=shapely.distance(pts,metal['GND'])-width/2
                out+=dl*np.array([N,matched.sum(),(matched&(gap<=.13)).sum(),(matched&(gap>=.49)).sum()])
            rows.append(dict(layer=ext,net=family+'_P',width_mm=w,tested_pitch_mm=pitch,total_mm=round(out[0],4),near_pitch_mm=round(out[1],4),near_pitch_close_side_mm=round(out[2],4),near_pitch_open_side_mm=round(out[3],4)))
    return {'sample':rows,'copper_film_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for ext in ('gtl','gbl') for p in folder.glob('*.'+ext)}}
if __name__=='__main__': print(json.dumps(dict(zip(('consolidated','exact95'),map(sample,map(Path,sys.argv[1:3])))),indent=2))

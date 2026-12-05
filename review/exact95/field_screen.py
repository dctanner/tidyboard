"""Re-evaluate nominal outer-layer examples, not launch, eye or cable impedance.
Use the same physical mask/foil/dielectric assumptions and odd-mode FEM as the
historical traveler, with measured pair pitch and explicitly hypothetical symmetric sides.
Side copper is not symmetric everywhere. The coarse corners are process sensitivities.
"""
import csv,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'manufacturing/si'))
from field import solve
w=csv.writer(sys.stdout,lineterminator='\n');w.writerow('example width_mm pitch_mm side_gap_mm etch_bias_mm base_minus_top_mm thickness_scale dk_scale mesh_um Zdiff_ohm'.split())
for name,width,pitch in [('host-long-exact',.160,.325),('host-legacy-escape',.160,.400),('HDMI-TX0',.109,.261),('service',.138,.294)]:
    for side in (.20,3.):
        for e,t,h,dk,m in [(0,.016,1.,1.,.005),(0,.016,1.,1.,.0025),(-.015,.024,1.05,.97,.005),(.015,.008,.95,1.03,.005)]:
            z=solve('outer',width,pitch,side,e,t,m,h,dk);w.writerow((name,width,pitch,side,e,t,h,dk,m*1000,round(z,3)));sys.stdout.flush()

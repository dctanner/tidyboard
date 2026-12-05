"""Generate original conservative maximum-material review bodies, not cosmetic models.
Inputs are scalar public drawing dimensions, not STEP data. Units mm; rect coords
are in unflipped KiCad footprint coordinates (X right, Y *down*, Z up).
Requires build123d 0.13. Do not use these solids as solder/terminal models.
"""
from pathlib import Path
# xmin,ymin,xmax,ymax, min,max Z; maximum stated tolerance expanded around assembly datum.
BODIES={
    'Amphenol-1004':(-11.40,-1.79,11.40,1.79,0,4.10), # 10164227 Rev C sheet 4: upper socket-body tolerance, not board spacing
    'CM5-stack4':(-3.50,-51.5,36.5,3.5,4.0,7.714),
    'DF40HC3-100':(-11.40,-1.79,11.40,1.79,0,3.05), # Hirose D=2.9±.15; includes unmated extremes
    'HC-FPC-05-20-16RLTAG':(-5.845,-1.60,5.845,3.85,0,2.15), # closed, not open latch
    'HDMI-101W':(-3.325,-2.886,3.325,5.214,0,3.65), # H3±.15 + mated spring travel .5
    'USB4081':(-4.62,-3.135,4.62,4.865,0,3.41), # GCT Rev A1 8.94 W, 7.05 shell, 3.26 H; expanded .15 mm, no fillets modeled
    'TYPEC-324-BCP24':(-4.90,-4.29,4.90,5.68,0,3.36),
    'TYPEC-304J-BCP16':(-4.57,-2.98,4.57,5.18,0,3.65), # includes rear solder feet; z shell allocation, not opening 2.52
    'TF-123-ARP9H15':(-5.725,-3.7925,5.725,2.4075,0,1.70),
    'HDGC0802WV-S-10P':(-5.265,-1.80,5.215,1.80,0,2.05), # includes cap/standoff
    'XT60PW-M':(-4.30,-16.55,11.50,2.10,0,8.70),
    'G2RL-1-E':(-2.60,-2.40,10.10,26.60,0,15.70),
    'OKR-T10-W12-C':(-5.46,-6.20,5.46,2.85,0,17.02), # flush seated C90, not an installed standoff
    'CM5-stack3':(-3.50,-51.5,36.5,3.5,3.0,6.714), # board and MAX component height, all top area conservatively filled
}
NAMES={'CN1':'DF40HC3-100','CN2':'DF40HC3-100','J101':'HC-FPC-05-20-16RLTAG','HDMI1':'HDMI-101W','J610':'TYPEC-304J-BCP16','J611':'USB4081','J104':'TF-123-ARP9H15','J105':'HDGC0802WV-S-10P','J201':'XT60PW-M','K301':'G2RL-1-E','U500':'OKR-T10-W12-C','MODULE1':'CM5-stack3'}

def generate(only=None):
    from build123d import Box, Cylinder, Align, Pos, export_step
    for name,(x,y,X,Y,z,Z) in BODIES.items():
        if only is not None and name not in only:continue
        s=Pos(x,-Y,z)*Box(X-x,Y-y,Z-z,align=(Align.MIN,)*3)
        if name.startswith('CM5-stack'):
            for xx in (0,33):
                for yy in (0,48):s-=Pos(xx,yy,z-.01)*Cylinder(1.35,Z-z+.02,align=(Align.CENTER,Align.CENTER,Align.MIN))
        s.label='FIT ENVELOPE - '+name
        export_step(s,Path(__file__).parent/(name+'-envelope.step'))
if __name__=='__main__':generate()

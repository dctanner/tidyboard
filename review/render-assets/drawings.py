#!/usr/bin/env python3
"""Original nominal illustration solids (CC0), NOT manufacturer CAD. build123d 0.11.1.
Run in a scratch directory: python drawings.py OUTPUT. No outside geometry inputs.
The component side is +Z; positive Y goes up the canonical unflipped footprint.
"""
from pathlib import Path
import sys
from build123d import Box, Cylinder, Compound, Color, Pos, Rot, Axis, export_step

black=(.075,.076,.080); graphite=(.16,.16,.17); metal=(.72,.74,.75); gold=(.83,.65,.22); ivory=(.89,.88,.83); darkgreen=(.055,.28,.14)

def piece(shape, name, color, x,y,z):
    shape=Pos(x,y,z)*shape; shape.label=name;shape.color=Color(*color);return shape

def box(name,color,x,y,z,l,w,h):return piece(Box(l,w,h),name,color,x,y,z)
def cyl(name,color,x,y,z,r,h,rx=0):return piece(Rot(rx,0,0)*Cylinder(r,h),name,color,x,y,z)

def amphenol():
    # Drawing 10164227 Rev C sheet 4: 100-way, two 50-contact rows on .4;
    # GF-LCP, NO hold-down, 3.90 high / 4.00 mated. Two gold spring faces
    # per position surround raised pick-up tongue. Stamp geometry is illustrative.
    s=[box('Moulding floor',black,0,0,.65,22.60,3.00,1.20)]
    for sign in (-1,1):
        s.append(box('End guide',black,11.0*sign,0,2.45,.60,3.00,2.90))
        s.append(box('Raised end guide',black,10.35*sign,0,3.64,.80,2.72,.52))
        s.append(box('Socket rail',black,0,sign*1.34,2.47,21.60,.32,2.83))
    s.append(box('Longitudinal mating island',black,0,0,2.53,20.52,.91,2.58))
    for side in (-1,1):
        for i in range(50):
            x=9.8-.4*i
            s += [box('Stamped SMT foot',metal,x,side*1.49,.072,.12,.42,.12),
                  box('Gold spring outer',gold,x,side*1.14,3.22,.12,.13,1.18),
                  box('Gold spring inner',gold,x,side*.48,3.28,.12,.09,.96)]
    s.append(cyl('Pin one mould index',graphite,10.84,-.89,3.913,.12,.025));return s

def okr():
    # Murata MDC_OKR-T/10-W12.A09 fig 2 case C90 / page 1 typical unit.
    # Pad 1 at -3.4 in footprint; view in front of choke: pin 1 is on RIGHT.
    # Component positions/numbering on rear are illustrative, not Murata layout/IP.
    s=[box('SIP epoxy glass board',darkgreen,0,-1.61,8.25,10.4,1.28,16.50),
       box('5-way moulded pin carrier',black,0,.12,1.12,9.25,2.10,2.24)]
    for i in range(5):
        x=-3.4+i*1.7
        s.extend([cyl(f'P{i+1} matte tin lead',metal,x,0,-.7,.405,6.2),box('Pin carrier shoulder',graphite,x,.22,2.35,.95,1.35,.55)])
    sh=Box(9.48,4.85,9.70);sh=sh.chamfer(1.1,None,sh.edges().filter_by(Axis.Y));s.append(piece(sh,'Shielded choke ferrite',(.25,.26,.27),0,1.46,10.62));s += [cyl('Choke rim',graphite,0,3.94,10.60,4.00,.18,90),cyl('Ferrite centre',(.30,.31,.32),0,4.05,10.60,3.66,.15,90)]
    for x in [-2.45,2.45]:
        s += [box('Chip capacitor ceramic',(.53,.36,.20),x,-.05,3.78,3.05,1.92,1.62)]
        for dx in [-1.50,1.50]:s.append(box('Capacitor wrap terminal',metal,x+dx,-.03,3.78,.37,1.99,1.66))
    for x,z,w,h in [(-2.45,6.3,2.5,2.8),(1.2,6.4,2.6,2.8),(-2.5,12.1,2.1,2.0),(1.1,10.3,2.9,3.0)]:
        s.append(box('Reverse side device',black,x,-2.58,z,w,.66,h));
        for side in (-1,1):
            for k in range(3):s.append(box('SMD termination',metal,x+side*w*.49,-2.35,z+(k-1)*.59,.38,.26,.25))
    s.append(cyl('Fiducial',gold,4.15,-.95,15.70,.37,.06,90));return s

def ts1928():
    # XKB TS-1928-B A1: 2.80x1.95 flat top actuation, 3.00 across tabs;
    # black PPA + PI, white PA cover, four silver plated terminals, 0.60 height.
    base=Box(2.8,1.95,.31);base=base.fillet(.14,base.edges().filter_by(Axis.Z));s=[piece(base,'PPA body',black,0,0,.185)]
    top=Box(2.77,1.90,.07);top=top.fillet(.14,top.edges().filter_by(Axis.Z));s.append(piece(top,'White PA cover',ivory,0,0,.375));s.append(cyl('PI actuation membrane',graphite,0,0,.45,.73,.10));s.append(cyl('Knob',black,0,0,.54,.40,.12));
    for x in (-1.36,1.36):
        for y in (-.60,.60):s.append(box('Ag plated phosphor bronze',metal,x,y,.085,.28,.34,.17))
    return s

def radial():
    # Panasonic FR series: EEU-FR1E102, D10 x L20, P5, terminal diameter .6.
    # Terminals shown trimmed (illustration, not a solder process requirement).
    s=[cyl('Rubber bung',black,2.5,0,.27,4.8,.54),cyl('Aluminium can',metal,2.5,0,10.15,4.96,19.70),cyl('Dark sleeve',(.09,.11,.13),2.5,0,10.1,5,19.30),cyl('Rolled rim',metal,2.5,0,19.84,4.88,.23)]
    for x in (0,5):s.append(cyl('Tinned lead',metal,x,0,-1.1,.30,3.2))
    for k in range(7):s.append(box('Negative sleeve dash',ivory,7.49,0,1.9+2.6*k,.034,.85,1.6))
    for deg in (0,120,240):
        vent=Rot(0,0,deg)*(Pos(1.57,0,0)*Box(3.15,.12,.02));s.append(piece(vent,'Scored vent',graphite,2.5,0,20.008))
    return s

def poscap():
    # Panasonic 10TPB220ML product table (7.30 x 4.30 x 2.80 nominal).
    body=Box(7.30,4.30,2.70);body=body.chamfer(.17,None,body.edges().filter_by(Axis.Z));s=[piece(body,'Polymer tantalum moulding',graphite,0,0,1.45),box('Anode band',ivory,-2.90,0,2.802,.48,4.04,.012)]
    for side in (-1,1):s.extend([box('Underfoot',metal,side*2.97,0,.064,1.35,2.4,.126),box('Termination',metal,side*3.59,0,.37,.14,2.4,.65)])
    return s

def ryq():
    # TI RYQ0021A, TPS552892 data sheet SLVSH28A package outline. Thermal
    # rails 7..11 run full length underneath, unlike a generic 20-terminal QFN.
    mold=Box(4.97,2.97,.89);mold=mold.fillet(.07,mold.edges().filter_by(Axis.Z));s=[piece(mold,'VQFN epoxy',black,0,0,.515),cyl('Pin one mark',(.44,.44,.44),-2.01,.99,.961,.16,.014)]
    for x in (-2.31,2.31):
        for y in (-.75,-.25,.25,.75):s.append(box('Peripheral wettable face',metal,x,y,.098,.38,.25,.195))
    for x in (-2.04,-1.54,1.54,2.04):
        for y in (-1.30,1.30):s.append(box('Peripheral wettable face',metal,x,y,.098,.25,.40,.195))
    for x in [-1.04,-.54,0,.54,1.04]:s.append(box('Power rail',metal,x,0,.087,.25,3,.174))
    return s

if __name__=='__main__':
    dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
    for name,fn in [('10164227-1004A1RLF',amphenol),('OKR-T10-W12-C',okr),('TS-1928-B',ts1928),('TPS552892-RYQ0021A',ryq),('Panasonic-EEU-FR1E102',radial),('Panasonic-10TPB220ML',poscap)]:
        a=Compound(children=fn());a.label=name+' drawing illustration';export_step(a,dest/(name+'.step'));print(name, len(a.solids()),a.bounding_box())

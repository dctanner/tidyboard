#!/usr/bin/env python3
"""Reference-only component parking budget (mm²); NOT a fitted/routed result.
Uses KiCad 10.0.8 library measured courtyard bounding boxes, or stated hypothetical
engineering allowances for analog mic, LDO etc. No file or board writes.
"""
import json, os
import pcbnew as k

names = {
    'mux':'Package_SO:Texas_DYY0016A_TSOT-23-16_2x4.2mm_P0.5mm',
    'digital':'Sensor_Audio:InvenSense_ICS-43434-6_3.5x2.65mm',
    'amp':'Package_DFN_QFN:TQFN-16-1EP_3x3mm_P0.5mm_EP1.23x1.23mm',
    'sh':'Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal',
    'r4':'Resistor_SMD:R_0402_1005Metric', 'c4':'Capacitor_SMD:C_0402_1005Metric',
    'c6':'Capacitor_SMD:C_0603_1608Metric', 'fb6':'Inductor_SMD:L_0603_1608Metric',
    'c8':'Capacitor_SMD:C_0805_2012Metric',
    'codec':'Package_DFN_QFN:VQFN-32-1EP_5x5mm_P0.5mm_EP3.15x3.15mm_ThermalVias',
}

def measure(lib, name):
    p = k.FootprintLoad(os.path.join(os.environ['KICAD10_FOOTPRINT_DIR'], lib+'.pretty'), name)
    box = p.GetCourtyard(k.F_CrtYd).BBox()
    return [box.GetWidth()/1e6, box.GetHeight()/1e6]

size = {n:measure(*f.split(':')) for n,f in names.items()}
# Analog mic body + 0.25 perimeter; not a generated/approved land. Small LDO, ESD parking only.
size.update(analog=[3.25,2.35], ldo=[3.8,3.2], esd=[1.6,1.1])
# Common preserves the existing J105 domain: interface mux, 1 bypass, 4 pulls
# (select low, audio BCLK/WS/TX low), optional *parked* selection resistor,
# isolated two-wire, two beads and post-bead caps. Keep these in both arms.
common = dict(mux=1,c4=3,r4=5,sh=1,fb6=2)
# ICS: .1u+1u, data R+PD. Amp: .1u+10u, shutdown PD, gain open.
split = dict(digital=1,amp=1,c4=3,c6=1,r4=3)
# TI Fig8-1: six .1u and four 10u + two 22u; Same Sky p3: mic decoup,
# two AC caps, RF cap, small supply bead (proxy area = 0402 resistor), ESD.
# Separate 1.8V LDO+2 caps; conservative dedicated I2C pulls, reset pull.
integ = dict(codec=1,analog=1,c4=10,c6=6,c8=2,ldo=1,r4=4,esd=1)

def area(bom):return round(sum(size[k][0]*size[k][1]*v for k,v in bom.items()),2)
print(json.dumps({'kicad':k.Version(),'bbox_dimensions_mm':size,'common_mm2':area(common), 'split_only_mm2':area(split),'ti_only_mm2':area(integ), 'split_total_mm2':round(area(common)+area(split),2),'ti_total_mm2':round(area(common)+area(integ),2)}, indent=2))

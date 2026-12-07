#!/usr/bin/env python3
"""Small regression oracle; pipe extract.py JSON on stdin, no network/writes."""
import json, sys

def require(test, message):
    if not test:
        raise ValueError(message)

d = json.load(sys.stdin)
mic, amp, hat = (d[k] for k in ('mic','amp','seeed_v1'))
require(mic['functional_pth_xy_drill_od_mm']['IC1.3'] == [8.255,7.822,1.025,1.625], 'MIC port transform/drill/ring')
require(mic['focus_mapped_pins']['IC1.6'] == ['DATA','N$1'] and mic['net_metrics']['BCLK']['via_drills_mm']==[0.5], 'MIC data/clock')
require(amp['focus_mapped_pins']['U1.9']==['OUTP','N$6'] and 'FB1.1' in amp['net_metrics']['N$6']['pads'] and set(amp['net_metrics']['VO+']['pads'])=={'FB1.2','C5.1','X1.2'},'AMP positive bridge leg')
require(amp['net_metrics']['VO-']['widths_mm']==[0.8128] and not amp['net_metrics']['VO-']['via_drills_mm'], 'AMP negative output routing')
require(hat['outline_centerline_mm']==[65.024,29.972] and hat['focus_mapped_pins']['U2.19']==['SPK_RN','N$12'] and 'L7.1' in hat['net_metrics']['N$12']['pads'] and 'J2.+' in hat['net_metrics']['N$47']['pads'] and 'L7.2' in hat['net_metrics']['N$47']['pads'],'HAT v1 J2 polarity')
require(all(x['rules']['layerSetup']=='(1*16)' for x in d.values()), 'layer count')
print('Three pinned SCH/BRD pairs: port, pins, bridge/filter polarity, route and board checks passed.')

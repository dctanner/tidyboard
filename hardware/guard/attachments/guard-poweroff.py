#!/usr/bin/env python3
"""Expedited read-only CM5 service. Requires python3-libgpiod >=2; no normal shutdown grace period."""
import os,sys,time

def monitor(req, offset, inactive, cut):
    # Level sample after edge request handles boot while warning is already asserted.
    if req.get_value(offset) == inactive:
        cut('low at startup');return
    while True:
        if req.wait_edge_events(timeout=0.25):
            if req.read_edge_events():cut('falling edge');return
        if req.get_value(offset)==inactive:cut('low');return

def poweroff(why):
    print('guard: '+why+'; expedited power-off',file=sys.stderr,flush=True)
    os.execl('/usr/bin/systemctl','systemctl','--force','poweroff')

def main():
    try:
        import gpiod
        from gpiod.line import Direction,Edge,Value
        chip=os.environ['GUARD_GPIOCHIP'];offset=int(os.environ.get('GUARD_LINE','23'))
        with gpiod.Chip(chip) as dev:
            assert dev.get_line_info(offset).name=='GPIO23','wrong line for this image'
            settings=gpiod.LineSettings(direction=Direction.INPUT,edge_detection=Edge.FALLING)
            with dev.request_lines(consumer='guard-poweroff',config={offset:settings}) as req:
                monitor(req,offset,Value.INACTIVE,poweroff)
    except Exception as exc:poweroff('cannot monitor: '+str(exc))
if __name__=='__main__':main()

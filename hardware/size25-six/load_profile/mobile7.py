"""Design allocations for the five-arm/two-wheel mobile variant. NOT a hardware limiter.
Terminal currents are DC supply amps, not servo register values. Positive RUN only;
charge, regenerative and short-circuit cases need independent protections.
Run standalone to reproduce the table from the evidence worksheet.
"""
import math
from budget import CYCLE, CAM5, STRESS, hot, normal, rms

PACK_CONT, PACK_PULSE = 7.0, 8.0
PULSE_SECONDS, WINDOW_SECONDS = 1.0, 10.0
# Budgets (I5 total, total motor J800 continuous, total motor during short pulse).
# The 12 V converter additionally supplies .045 A; pack() includes this once.
MODES = {'mobile': (4.5, 2.5, 3.0), 'USB-priority': (7.0, 1.4, 2.0)}

def corners():
    for mode, (i5, i12, peak12) in MODES.items():
        cont, pulse = hot(i12, i5), hot(peak12, i5)
        yield mode, i5, i12, peak12, cont, pulse, rms([(9,cont),(1,pulse)])

def check():
    assert math.isclose(sum(CYCLE[0][2]+CYCLE[0][3]), 1.18)
    assert math.isclose(sum(CYCLE[2][2]+CYCLE[2][3]), .85)
    assert max(STRESS['slope drive + carry grip'], STRESS['two rated C018 + other holds + wheel hold']) <= MODES['mobile'][1]
    for _, _, _, _, steady, pulse, rms10 in corners():
        assert steady < PACK_CONT and pulse < PACK_PULSE and rms10 < PACK_CONT
    assert hot(2.5, 7.) > PACK_CONT and hot(3., 7.) > PACK_PULSE  # forbidden combined maxima
    assert hot(3.15, 7.) > PACK_PULSE  # lost motion exclusion must not be treated as a rated mode
    assert rms([(9, 7.),(1, 8.)]) > PACK_CONT  # the pack ratings cannot just be tiled indefinitely

if __name__ == '__main__':
    check()
    for row in corners():print(row[0], 'I5 / I12 / I12 peak; pack steady / pulse / 10s RMS:', *(f'{x:.3f}' for x in row[1:]))
    print('Estimated nominal mission pack RMS:', round(rms([(t,normal(sum(arm+wheels),CAM5)) for t,_,arm,wheels in CYCLE]),3), 'A; not measured')

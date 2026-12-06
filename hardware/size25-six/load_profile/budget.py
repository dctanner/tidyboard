"""Offline size25-six duty worksheet. A at each named port, positive to load.
Illustrations are not data or release limits. No robot interface or CLI inputs.
Run `python3 budget.py` for the tables in ROBOT-POWER.md.
"""
import math


def pack(i12, i5, vin5, vin12, eta5, eta12, v5=5.25, v12=12.25):
    """Use local differential converter input volts, not OCV. Forward RUN only."""
    values = (i12, i5, vin5, vin12, eta5, eta12, v5, v12)
    if (not all(math.isfinite(v) for v in values) or min(i12, i5) < 0
            or min(vin5, vin12, v5, v12) <= 0 or not (0 < eta5 <= 1 and 0 < eta12 <= 1)):
        raise ValueError('invalid forward RUN corner; do not credit reverse power')
    return i5*v5/(vin5*eta5) + (i12+.045)*v12/(vin12*eta12) + .020


def rms(segments):
    if not segments or not all(math.isfinite(t) and t > 0 and math.isfinite(i) for t, i in segments):
        raise ValueError('invalid segments')
    return math.sqrt(sum(t*i*i for t, i in segments) / sum(t for t, i in segments))


# Source: V1 budget planning camera/fan watts; no HAT on size25-six. Reflected
# IO, switched accessories, VCONN etc. are separate from typical CM5 module.
# Disconnected PCIe, no VCONN cable and HDMI off describe a scenario only.
CAM5 = sum((.9, .10, .75/5, 3/5, 1/5, .10))
FULL5 = sum((2.50, .45, 1.5, 1.5, .25, .20, .35, 1, .055, .10))
TEST5 = 8.50  # .595 stress margin includes .050 reserved for second VCONN
# seconds, name, arms (shoulder, elbow, flex, roll, gripper), wheels (L,R).
# HS 0.240 A unloaded per unit + illustrative 0.060 A per wheel traction;
# not a current-vs-speed curve. V1 9 W arm group at 12 V; holds/times assumed.
CYCLE = (
    (4, 'DRIVE', (.20, .15, .07, .04, .12), (.30, .30)),
    (1, 'PARK after DRIVE', (.20, .15, .07, .04, .12), (.25, .25)),
    (4, 'ARM', (.30, .20, .08, .05, .12), (.05, .05)),
    (1, 'PARK after ARM', (.25, .18, .07, .05, .12), (.05, .05)),
)
STRESS = {  # not additive to CYCLE, not guaranteed faults or part ratings
    'slope drive + carry grip': 2*.90 + sum(CYCLE[0][2]),  # assumed HS draw
    'two rated C018 + other holds + wheel hold': 2*.9 + .15+.10+.35 + 2*.05,
    'loss of interlock (loaded wheels + stressed moving arm)': 2*.90 + 16.2/12,
    'one C018 high lock + four unloaded idle C018 + wheel holds': 2.97 + 4*.033 + 2*.05,
    'both HS blocked (nominal spec point) + carry grip': 2*2.4 + sum(CYCLE[0][2]),
}


def normal(i12, i5=CAM5):
    return pack(i12, i5, 11.6, 11.6, .90, .90, 5, 12)


def hot(i12, i5=TEST5):
    return pack(i12, i5, 9.70, 9.70, .85, .85)


def charge(vbat=12.60, icharge=2.022, vad=15, efficiency=.90):
    """Illustrative CC power demand before input DPM, CV or thermal limiting.
    Charger bias/status allocation .01 A assumed at adapter; actual topology
    allocates coil outside the charger input shunt. Positive charge magnitude.
    """
    if not (0 < efficiency <= 1 and min(vbat, icharge, vad) > 0):
        raise ValueError('invalid charge corner')
    charger = vbat*icharge/(vad*efficiency)  # R105 power-stage allocation
    return charger, charger + .010 + vad/(360+82)  # upstream bias/status + relay


def report():
    print('Illustrative positive RUN levels only; not qualification or maxima.')
    print('5 V camera mission / allocated active / test ceiling A:', CAM5, round(FULL5, 3), TEST5)
    print('phase, duration s, J800 A, pack A camera nominal, pack A full 5V hot')
    motor, bat, bat_hot = [], [], []
    for t, name, arm, wheels in CYCLE:
        i = sum(arm) + sum(wheels)
        print(f'{name}, {t}, {i:.3f}, {normal(i):.3f}, {hot(i):.3f}')
        motor.append((t, i)); bat.append((t, normal(i))); bat_hot.append((t, hot(i)))
    print('RMS', *(f'{rms(x):.3f}' for x in (motor, bat, bat_hot)))
    for name, i in STRESS.items():
        print(f'{name}: {i:.3f} A J800, {hot(i):.3f} A hypothetical pack demand')
    for label, func in [('motor', lambda x: x), ('pack', hot)]:
        print(label, 'continuous / pulse / square-wave RMS:',
              *(f'{i:.5f}' for i in (func(2), func(3), rms([(9,func(2)),(1,func(3))]))))
    print('charger shunt / adapter A nominal, requested before limiting:', *charge())
    print('charger shunt / adapter A low-line 85%, before limiting:', *charge(vad=14.25, efficiency=.85))


if __name__ == '__main__':
    report()

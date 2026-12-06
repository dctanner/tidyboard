"""Read-only sensitivity screen, no hardware/serial/network. Not a release checker."""
from math import sqrt, isclose
from pathlib import Path
import runpy

pc = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'hardware/guard/tools/pack_contract.py'))
vin, eta, v5, v12 = (pc[k] for k in ('VIN', 'ETA', 'V5', 'V12'))
def nc(i12, i5):
    return (v5*i5 + v12*(i12+pc['BLEED']))/(eta*vin)+pc['BIAS']

def main():
    assert all(isclose(nc(i, pc['I5']), pc['pack'](i)) for i in (0,2,3))
    idle, moving, rated = .03, .18, .90  # C018 at 12 V only, not holding-current ratings
    hs_free = .24  # Waveshare ST3215-HS, NOT generic ST3215/C018 wheel
    w_loaded, w_park = .75, .05  # chosen sensitivity values only; no HS rated/hold trace
    scenarios = {
        'Drive: HS wheels unloaded moving, 5 C018 supported idle': 2*hs_free+5*idle,
        'Drive: assumed .75 A/wheel, 5 supported idle': 2*w_loaded+5*idle,
        'Drive: assumed .75 A/wheel, 1 arm axis at rated-point current, 4 idle': 2*w_loaded+rated+4*idle,
        'Arm: 2 axes unloaded moving, 3 supported idle, assume .05 A/stopped wheel': 2*moving+3*idle+2*w_park,
        'Arm: 2 axes at rated-point current, 3 supported idle, assume .05 A/wheel': 2*rated+3*idle+2*w_park,
        'Arm: 2 axes + 1 hold at rated-point current, 2 supported idle, assume .05 A/wheel': 3*rated+2*idle+2*w_park,
    }
    print('Conditional examples; no actual motor or 5 V measurements. INPUT: 9.70 V, eta .85 each.')
    print('scenario | motor A | NC A (5V=3 A illustrative) | NC A (5V=8.5 A allocated)')
    for label, i in scenarios.items(): print(f'{label} | {i:.2f} | {nc(i,3):.2f} | {nc(i,8.5):.2f}')
    print('NC ceiling A | max motor A at full 5 V allocation (negative = impossible)')
    for b in (1,3,5,9,10,11): print(f'{b} | {((b-pc["BIAS"])*vin*eta-v5*pc["I5"])/v12-pc["BLEED"]:.3f}')
    print(f'Full 5 V, no motor: {nc(0,8.5):.3f} A including bias; 9/11 1:10 square envelope RMS: {sqrt(.9*9**2+.1*11**2):.4f} A')
    assert nc(0,8.5)>5 and nc(1.99,8.5)<9 and nc(2.86,8.5)>9
    assert [(round(i,2), round(nc(i,3),2), round(nc(i,8.5),2)) for i in scenarios.values()] == [
        (.63,2.93,6.44),(1.65,4.45,7.95),(2.52,5.74,9.24),
        (.55,2.81,6.32),(1.99,4.95,8.46),(2.86,6.25,9.75)]
if __name__ == '__main__': main()

"""Total FB copper resistance used as an upper bound regardless of star-tap position."""
import math
import pcbnew as k


def fb_path(board):
    b = k.LoadBoard(str(board))
    rho = .01724 * (1 + .00393 * 80) / 1000  # 100 C, ohm mm
    resistance = .10  # pad/spreading allowance, must be qualified
    count = 0
    for track in b.GetTracks():
        if track.GetNetname() != 'CC_BIAS_FB':
            continue
        count += 1
        if isinstance(track, k.PCB_VIA):
            resistance += rho * 1.60 / (math.pi * track.GetDrillValue()/1e6 * .018 * .9)
        else:
            foil = .035 if track.GetLayer() in (k.F_Cu, k.B_Cu) else .0152
            resistance += rho * track.GetLength()/1e6 / (foil * .9 * track.GetWidth()/1e6)
    assert count > 0
    return resistance

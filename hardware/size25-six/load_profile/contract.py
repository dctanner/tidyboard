"""Counterfactual supervisor requirements model; no GPIO, timer driver or HAL.
Inputs below stand for *independent, verified* physical observations, not host
command echoes. No such dual-group interlock is installed on this revision.
Times in seconds. Production tolerances/latencies must tighten these limits.
"""
from dataclasses import dataclass
from enum import Enum, auto
from math import isfinite


class State(Enum):
    OFF = auto()
    STARTUP = auto()
    PARK_DRIVE = auto()  # braking wheels; no new motion until settled
    DRIVE = auto()
    PARK_ARM = auto()    # parking arm; no new motion until settled
    ARM = auto()
    CHARGE = auto()
    FAULT = auto()


@dataclass(frozen=True)
class Proof:
    # Unknown/missing is false. Held group 'still' means actual motion, residual
    # correction/torque AND signed current/energy within qualified hold bounds.
    healthy: bool = False  # independent watchdog, sensor validity, UV/OV/temp, supply/interlocks
    ready: bool = False    # identity, cold staged start and torque readback complete
    arm_still: bool = False
    wheels_still: bool = False
    signed_ok: bool = False  # independent V/I/regen/time envelope, including fast peaks
    run_isolated: bool = False  # safe mechanical support, OFF, de-energized, no backfeed
    charger_isolated: bool = False


class Contract:
    # EXAMPLE acceptance sampling for mechanical settle only; does not police
    # electrical peaks. Fault response and safe mechanical stop are independent.
    max_gap = .025
    dwell = .50
    def __init__(self):
        self.state = State.OFF
        self.last = self.still_since = None

    def step(self, t, request, p):
        def fail():
            self.state = State.FAULT
            return self.state
        if (self.state == State.FAULT or not isfinite(t) or not p.healthy
                or request not in ('off','start','park','drive','arm','charge')
                or (self.last is not None and (t <= self.last or t-self.last > self.max_gap))):
            return fail()
        self.last = t
        s = self.state
        if s == State.CHARGE:
            if not p.run_isolated or request not in ('charge', 'off'):
                return fail()
            if request == 'off' and p.charger_isolated:
                self.state = State.OFF
            return self.state
        if s == State.OFF:
            self.still_since = None
            if request == 'charge' and p.run_isolated:
                self.state = State.CHARGE
            elif request == 'start' and p.charger_isolated and p.run_isolated:
                self.state = State.STARTUP
            elif request != 'off':
                return fail()
            return self.state
        if not (p.charger_isolated and p.signed_ok):
            return fail()
        if request == 'off':
            if not p.run_isolated:  # no automatic powered movement to park on a fault
                return fail()
            self.state = State.OFF
        elif s == State.STARTUP:
            if request not in ('start','park'):
                return fail()
            if p.ready and p.arm_still and p.wheels_still:
                self.state = State.PARK_ARM
        elif not p.ready:
            return fail()
        elif s in (State.DRIVE, State.ARM):
            drive = s == State.DRIVE
            if not (p.arm_still if drive else p.wheels_still):
                return fail()  # stationary group moved or lost hold proof
            if request == 'park':
                self.state = State.PARK_DRIVE if drive else State.PARK_ARM
                self.still_since = None
            elif request != ('drive' if drive else 'arm'):
                return fail()
        elif s in (State.PARK_DRIVE, State.PARK_ARM):
            # The other bank must remain restrained even DURING coast/lowering.
            if not (p.arm_still if s == State.PARK_DRIVE else p.wheels_still):
                return fail()
            if request not in ('park','drive','arm'):
                return fail()
            if p.arm_still and p.wheels_still:
                if self.still_since is None:
                    self.still_since = t
                if t-self.still_since >= self.dwell and request != 'park':
                    self.state = State.DRIVE if request == 'drive' else State.ARM
                    self.still_since = None
            else:
                self.still_since = None
        return self.state


def reverse_event(*, returned_J, reverse_peak_A, slew_A_per_us, duration_s,
                  separation_s, initial_V, remote_peak_V, allowed_terminal_V):
    """Independent bounds on ONE complete return event at the downstream port.
    Use upper magnitude/energy/time/voltage and lower gap with uncertainty;
    not net pack watts, signed cancellation, or an uncalibrated logger sample.
    Assumes the guard's qualified C/ESR/L/R/temperature window. For a first
    event use actual known quiescent time, not an invented infinite gap.
    """
    vals = (returned_J, reverse_peak_A, slew_A_per_us, duration_s, separation_s,
            initial_V, remote_peak_V, allowed_terminal_V)
    if (not all(isfinite(x) and x >= 0 for x in vals) or duration_s <= 0
            or slew_A_per_us > .05 or separation_s < 1 or initial_V > 12.25
            or allowed_terminal_V < 12.60 or remote_peak_V > min(12.60, allowed_terminal_V)):
        return False
    return ((reverse_peak_A <= .20 and returned_J <= .001) or
            (reverse_peak_A <= .025 and duration_s <= 1 and returned_J <= .30))


def allowed_bouts(bouts, continuous, peak):
    """Candidate positive-port envelope: (start, end, level) for complete
    piecewise-constant nonnegative segments incl startup, gap-free record.
    Use conservative upper current/time uncertainties before calling; reject
    undersampled captures upstream. No qualification of faults or regen here.
    """
    if not bouts or not 0 < continuous < peak:
        return False
    start = last_start = last_end = None
    for t, end, i in bouts:
        if (not all(isfinite(v) for v in (t,end,i)) or end <= t or i < 0 or i > peak
                or (last_end is not None and t != last_end)):
            return False
        if i > continuous:
            if start is None:
                if last_start is not None and t-last_start < 10:
                    return False
                start = last_start = t
            if end-start > 1:
                return False
        else:
            start = None
        last_end = end
    return True

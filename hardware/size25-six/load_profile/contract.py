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
    discharged: bool = False  # independent physical rail discharge/reset window
    local_arm: bool = False   # physical button level, not a host command


class Contract:
    # EXAMPLE acceptance sampling for mechanical settle only; does not police
    # electrical peaks. Fault response and safe mechanical stop are independent.
    max_gap = .025
    dwell = .50
    def __init__(self, *, park_deadline=None):
        # No default stopping time. Supplied value must be qualified for the
        # actual mechanism/load/slope and includes observation, response and dwell.
        self.park_deadline = park_deadline
        self.state = State.OFF
        self.last = self.still_since = self.reset_since = self.park_start = None
        self.arm_prev = True  # held high at boot is not a fresh edge

    def step(self, t, request, p):
        def fail():
            self.state = State.FAULT
            return self.state
        if (self.state == State.FAULT or not isfinite(t) or not p.healthy
                or request not in ('off','start','park','drive','arm','charge')
                or (self.last is not None and (t <= self.last or t-self.last > self.max_gap))):
            return fail()
        self.last = t
        fresh_edge = p.local_arm and not self.arm_prev
        self.arm_prev = p.local_arm
        s = self.state
        if s == State.CHARGE:
            if not p.run_isolated or request not in ('charge', 'off'):
                return fail()
            if request == 'off' and p.charger_isolated:
                self.reset_since = None
                self.state = State.OFF
            return self.state
        if s == State.OFF:
            self.still_since = None
            reset_ok = p.charger_isolated and p.run_isolated and p.discharged
            if request == 'off':
                if not reset_ok or p.local_arm:
                    self.reset_since = None
                elif self.reset_since is None:
                    self.reset_since = t
            elif request == 'charge' and p.run_isolated:
                self.reset_since = None
                self.state = State.CHARGE
            elif (request == 'start' and reset_ok and fresh_edge and self.reset_since is not None
                  and t-self.reset_since >= 1 and self.park_deadline is not None
                  and isfinite(self.park_deadline) and self.park_deadline > self.dwell):
                self.reset_since = None
                self.state = State.STARTUP
            else:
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
                self.park_start = t
        elif not p.ready:
            return fail()
        elif s in (State.DRIVE, State.ARM):
            drive = s == State.DRIVE
            if not (p.arm_still if drive else p.wheels_still):
                return fail()  # stationary group moved or lost hold proof
            if request == 'park':
                self.state = State.PARK_DRIVE if drive else State.PARK_ARM
                self.park_start = t
                self.still_since = None
            elif request != ('drive' if drive else 'arm'):
                return fail()
        elif s in (State.PARK_DRIVE, State.PARK_ARM):
            # The other bank must remain restrained even DURING coast/lowering.
            if not (p.arm_still if s == State.PARK_DRIVE else p.wheels_still):
                return fail()
            if request not in ('park','drive','arm'):
                return fail()
            if (t-self.park_start >= self.park_deadline
                    and (not (p.arm_still and p.wheels_still) or self.still_since is None
                         or self.still_since + self.dwell > self.park_start + self.park_deadline)):
                return fail()  # fresh samples with overdue physical rest are not progress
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


def pulse_only(bouts, continuous, peak):
    """Pulse timing and amplitude ONLY, not RMS: (start, end, level) for complete
    piecewise-constant nonnegative segments incl startup, gap-free record.
    Use conservative upper current/time uncertainties before calling; reject
    undersampled captures upstream. No qualification of faults or regen here.
    """
    if not bouts or not all(isfinite(i) for i in (continuous, peak)) or not 0 < continuous < peak:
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


def pack_envelope(bouts, continuous, peak):
    """Whole record + every sliding ten-second window for a gap-free upper trace.
    Piecewise-constant upper levels incl ripple/intersample and timing uncertainty.
    Max of a sliding square integral occurs with either endpoint on a breakpoint.
    Negative/charge and fault survival are separate gates, not cancellation.
    """
    from bisect import bisect_right
    if not pulse_only(bouts, continuous, peak): return False
    t0, t1 = bouts[0][0], bouts[-1][1]
    if t1-t0 < 10: return False  # require real guard history, never zero padding
    edges, energy = [t0], [0.]
    for t, end, i in bouts:
        edges.append(end); energy.append(energy[-1]+(end-t)*i*i)
    def integral(x):
        j = min(bisect_right(edges,x)-1,len(bouts)-1)
        return energy[j]+(x-edges[j])*bouts[j][2]**2
    if energy[-1] > (t1-t0)*continuous**2: return False
    starts={max(t0,min(t1-10,t-d)) for t in edges for d in (0,10)}
    return all(integral(t+10)-integral(t) <= 10*continuous**2 for t in starts)

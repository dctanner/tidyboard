# `guard` — integration contract

One sheet `guard.kicad_sch` / board `guard.kicad_pcb`; top-level in this block. Integrate the following **one-pad** copper joins. Never parallel a bypass around either switch. Local TP lands are not rated wire terminals. All returns = battery-protected GND, not raw pack minus.

| Pad | Guard net | Required external connection |
|---|---|---|
| TP900.1 | `+PACK_PROTECTED` | Battery J301.1, upstream of core disconnect. |
| TP901.1 | `GND` | J301.2 and converter/CM5/servo return; power trunk, dedicated servo-return branch. |
| TP902.1 | `PACK_RUN` | **Both** rail5 TP500.1 and servo12 TP510.1. Rename their input globals to this; they must not touch `+PACK_PROTECTED` directly. |
| TP903.1 | `+12V_SERVO` | Regulated unswitched 12 V from servo12 TP512.1 **only**, eFuse input. |
| TP904.1 | `SERVO_12V_SW` | Downstream, to servo TP803.1 only. Local energy reservoir/bleeder cannot be removed. |
| TP905.1 | `POWER_LOW_N` | CM5 GPIO23 (CN1.77, module 47); open drain active LOW, pull-up here to TP907. Request expedited shutdown on falling level; also sample level on boot. |
| TP906.1 | `SERVO_ENABLE` | CM5 GPIO22 (CN1.23, module 46), active HIGH push-pull; stay input/pulled down until intentional software arm. Local hardware inhibits on warning/off. |
| TP907.1 | `HOST_3V3` | CM5 switched +3V3 only; warning pull-up, no cross-power supply. |

SW900 = local momentary ARM following pack installation/low-voltage shutdown, **not** an enclosure power switch. No automatic restart from ordinary pack rebound. Preserve the local protected-input sense pickoff and qualify maximum branch drop when relocating. Neither host GPIO is an e-stop. For the approved envelope and release gates see README.md. No reserve for a disconnected BMS/adapter insertion.
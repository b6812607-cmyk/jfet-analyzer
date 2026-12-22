# Validation — Lab 05 (JFET Transfer and Self-Bias)

Date: 2026-12-15
Environment: Windows, Python CLI project in `C:\Users\b6812607\jfet-analyzer`
Units used throughout: **V, mA, kΩ** (`mA × kΩ = V`).

Reference equations:

- Shockley (saturation): `I_D = I_DSS (1 - V_GS / V_P)^2` for `V_P <= V_GS <= 0`, `V_P < 0`.
- Cutoff: `V_GS <= V_P` → `I_D = 0`.
- Self-bias (gate grounded, `I_G ≈ 0`): `V_GS = -I_D·R_S`.
- Output loop: `V_DS = V_DD - I_D (R_D + R_S)`.
- Saturation check: `V_DS >= V_GS - V_P`.

## Verification Table (J1–J6)

| Case | Input / Condition | Expected (hand calculation) | Observed (actual program) | Result |
| --- | --- | --- | --- | --- |
| J1 | `IDSS = 8 mA`, `VP = -4 V`, `VGS = 0 V` | `8 · (1 - 0/(-4))² = 8.00 mA` = `IDSS` | `python transfer.py` → `I_D at V_GS = 0 V (I_DSS): 8.00 mA` | **PASS** |
| J2 | Same `IDSS`, `VP`; `VGS = VP = -4 V` | Cutoff → `I_D = 0.00 mA` | `python transfer.py` → `I_D at V_GS = V_P = -4.0 V (cutoff): 0.00 mA` | **PASS** |
| J3 | Same `IDSS`, `VP`; `VGS = -2 V` | `8 · (1 - (-2)/(-4))² = 8 · (0.5)² = 2.00 mA` | `python transfer.py` → `I_D at V_GS = -2.0 V: 2.00 mA` | **PASS** |
| J4 | `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`, `IDSS = 8 mA`, `VP = -4 V` | `IDQ = 2.00 mA`, `VGSQ = -2.00 V`, `VDSQ = 9.00 V`, `VGSQ - VP = 2.00 V`; `9.00 >= 2.00` → Saturation | `python self_bias.py` → `IDQ = 2.00 mA`, `VGSQ = -2.00 V`, `VDSQ = 9.00 V`, `SATURATION: VDSQ = 9.00 V >= VGSQ - VP = 2.00 V -> Shockley model valid` | **PASS** |
| J5 | Same as J4 with `VDD = 6 V` | Still `IDQ = 2.00 mA`, `VGSQ = -2.00 V`; `VDSQ = 6 - 2·(2+1) = 0.00 V`; `0.00 < 2.00` → model not valid, must warn | `python self_bias.py 6 2 1 8 -4` → `VDSQ = 0.00 V`, `WARNING: ohmic region: VDSQ = 0.00 V < VGSQ - VP = 2.00 V -> saturation model does not apply; this Q-point is not valid` (no success line) | **PASS** |
| J6a | `VP = +4 V` (invalid for N-channel) | Reject with error message, non-zero exit | `python transfer.py 8 4` and `python self_bias.py 15 2 1 8 4` → `Input error: V_P must be negative for an N-channel JFET (e.g. -4 V)`, exit code `1` | **PASS** |
| J6b | `VGS > 0`, e.g. `VGS = +0.5 V` with `IDSS = 8 mA`, `VP = -4 V` | Reject as outside Lab scope, error message | `python -c "from transfer import id_transfer; id_transfer(0.5, 8.0, -4.0)"` → `ValueError: V_GS must be <= 0 V (valid range V_P <= V_GS <= 0)`, exit code `1` | **PASS** |
| Extra | `python transfer.py 10 -4` (change `IDSS` from 8 to 10 mA) | Data and plot change: midpoint `2.50 mA`, `IDSS` point `10.00 mA` | `I_D at V_GS = -2.0 V: 2.50 mA`, `I_D at V_GS = 0 V (I_DSS): 10.00 mA`, plot regenerated | **PASS** |

## Hand Calculation — Transfer Case (J3)

Given `I_DSS = 8 mA`, `V_P = -4 V`, `V_GS = -2 V`. Check range:
`V_P = -4 V <= V_GS = -2 V <= 0 V`, so the Shockley equation applies.

```
I_D = I_DSS · (1 - V_GS / V_P)²
    = 8 mA · (1 - (-2 V) / (-4 V))²
    = 8 mA · (1 - 0.5)²
    = 8 mA · (0.25)
    = 2.00 mA
```

Program: `I_D = 2.00 mA` — matches.

## Hand Calculation — Self-Bias Case (J4) and Root Selection

Given `VDD = 15 V`, `R_D = 2 kΩ`, `R_S = 1 kΩ`, `I_DSS = 8 mA`, `V_P = -4 V`.
Gate is grounded and `I_G ≈ 0`, so `V_GS = -I_D·R_S = -I_D·(1 kΩ) = -(I_D in mA) V`.

Substitute into Shockley:

```
I_D = 8 · (1 - (-I_D)/(-4))²
I_D = 8 · (1 - I_D/4)²
I_D = 8 · (1 - I_D/2 + I_D²/16)
I_D = 8 - 4·I_D + 0.5·I_D²
0.5·I_D² - 5·I_D + 8 = 0
I_D² - 10·I_D + 16 = 0
(I_D - 2)(I_D - 8) = 0
I_D = 2 mA  or  I_D = 8 mA
```

Check the physical range `V_P <= V_GS <= 0` (`-4 V <= V_GS <= 0`):

- `I_D = 8 mA` → `V_GS = -8 V`, which is below `V_P = -4 V` → **reject** (outside range; device would be in cutoff, not saturation).
- `I_D = 2 mA` → `V_GS = -2 V`, inside `[-4 V, 0 V]` → **physical root**.

So `IDQ = 2.00 mA`, `VGSQ = -2.00 V`. Output loop:

```
VDSQ = VDD - IDQ·(RD + RS)
     = 15 V - 2 mA · (2 kΩ + 1 kΩ)
     = 15 V - 6 V
     = 9.00 V
```

Saturation check:

```
VGSQ - VP = -2 V - (-4 V) = 2.00 V
VDSQ = 9.00 V >= 2.00 V  ->  SATURATION, Shockley model valid
```

The closed-form expression used in `self_bias.py` gives the same smaller root:
`IDQ = 2·IDSS / (2·IDSS·k + 1 + sqrt(4·IDSS·k + 1))` with `k = RS/|VP| = 1/4 = 0.25 mA⁻¹`:

```
IDQ = 16 / (2·8·0.25 + 1 + sqrt(4·8·0.25 + 1))
    = 16 / (4 + 1 + sqrt(9))
    = 16 / 8
    = 2.00 mA
```

Program output for J4: `IDQ = 2.00 mA`, `VGSQ = -2.00 V`, `VDSQ = 9.00 V`,
`SATURATION` — matches.

## Hand Calculation — Warning Case (J5)

Same as J4 but `VDD = 6 V`. `IDQ` and `VGSQ` depend only on `IDSS`, `VP`, `RS`
so they remain `2.00 mA` and `-2.00 V`.

```
VDSQ = 6 V - 2 mA · (2 kΩ + 1 kΩ) = 6 V - 6 V = 0.00 V
VGSQ - VP = 2.00 V
0.00 V < 2.00 V  ->  saturation assumptions fail
```

Program output: `WARNING: ohmic region: VDSQ = 0.00 V < VGSQ - VP = 2.00 V -> saturation model does not apply; this Q-point is not valid`. No `SATURATION` line is printed — matches the requirement for a warning instead of a false success.

## Observed Command Outputs

### Transfer curve — default `IDSS = 8 mA`, `VP = -4 V`

```text
> python transfer.py
Transfer characteristic: 201 points, V_GS from -4.0 V to 0.0 V
I_D at V_GS = V_P = -4.0 V (cutoff): 0.00 mA
I_D at V_GS = -2.0 V: 2.00 mA
I_D at V_GS = 0 V (I_DSS): 8.00 mA
Saved plot: outputs/transfer_curve.png
```

### Transfer curve — `IDSS` changed to 10 mA

```text
> python transfer.py 10 -4
Transfer characteristic: 201 points, V_GS from -4.0 V to 0.0 V
I_D at V_GS = V_P = -4.0 V (cutoff): 0.00 mA
I_D at V_GS = -2.0 V: 2.50 mA
I_D at V_GS = 0 V (I_DSS): 10.00 mA
Saved plot: outputs/transfer_curve.png
```

### Self-bias — default J4

```text
> python self_bias.py
N-channel JFET self-bias analysis (gate grounded, IG = 0 => VGS = -ID*RS)
VDD=15 V  RD=2 kOhm  RS=1 kOhm  IDSS=8 mA  VP=-4 V
IDQ  = 2.00 mA
VGSQ = -2.00 V
VDSQ = 9.00 V
SATURATION: VDSQ = 9.00 V >= VGSQ - VP = 2.00 V -> Shockley model valid
```

### Self-bias — warning case J5 (`VDD = 6 V`)

```text
> python self_bias.py 6 2 1 8 -4
N-channel JFET self-bias analysis (gate grounded, IG = 0 => VGS = -ID*RS)
VDD=6 V  RD=2 kOhm  RS=1 kOhm  IDSS=8 mA  VP=-4 V
IDQ  = 2.00 mA
VGSQ = -2.00 V
VDSQ = 0.00 V
WARNING: ohmic region: VDSQ = 0.00 V < VGSQ - VP = 2.00 V -> saturation model does not apply; this Q-point is not valid
```

### Invalid input — J6

```text
> python transfer.py 8 4
Input error: V_P must be negative for an N-channel JFET (e.g. -4 V)
(exit code 1)

> python self_bias.py 15 2 1 8 4
Input error: V_P must be negative for an N-channel JFET (e.g. -4 V)
(exit code 1)

> python -c "from transfer import id_transfer; id_transfer(0.5, 8.0, -4.0)"
ValueError: V_GS must be <= 0 V (valid range V_P <= V_GS <= 0)
(exit code 1)
```

## Automated Tests

```text
> python -m pytest -q
39 passed
```

`tests/test_transfer.py` covers J1–J3, cutoff, `V_GS > 0`, invalid `IDSS`/`VP`,
curve generation, plot labels/units, CLI defaults/arguments and CLI rejection.
`tests/test_self_bias.py` covers J4, J5, negative `V_DS`, saturation boundary,
physical-root range, invalid inputs, report format and CLI behavior.

## Conclusion

All Lab 05 cases J1–J6 passed against independent hand calculations. The
program reports `SATURATION` only when `V_DSQ >= V_GSQ - VP`; when the model
assumptions fail it prints a `WARNING` and marks the Q-point as not valid.

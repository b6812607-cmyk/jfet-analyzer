# JFET Analyzer — N-channel JFET Transfer & Self-Bias (CLI)

Standalone Python CLI project for Lab 05 (ENG29 2121). It analyses an
N-channel JFET using the Shockley DC model:

- builds the transfer characteristic `I_D` vs `V_GS` from `IDSS` and `VP`,
  saves a labelled plot to `outputs/transfer_curve.png`;
- solves the DC self-bias circuit (gate grounded, `I_G ≈ 0`,
  `V_GS = -I_D·R_S`), selects the physical root in `VP <= V_GS <= 0`, reports
  `IDQ`, `VGSQ`, `VDSQ`, and checks `V_DS >= V_GS - VP`;
- prints a `WARNING` instead of a success when the saturation model does not
  apply (ohmic region or negative `V_DS`).

No web app, GUI or SPICE is used. A simple Matplotlib plot is the only output
file.

## Requirements and Install

- Python 3.10+
- `matplotlib` (plot), `pytest` (tests)

```bash
python -m pip install -r requirements.txt
```

If you only want to run the CLI, `python -m pip install matplotlib` is enough.

## Units

All inputs and outputs use **V, mA, kΩ**. Because `mA × kΩ = V`, Ohm's law
and the bias equation need no conversion factors. Console output spells the
resistance unit `kOhm` for Windows console compatibility.

| Quantity | Symbol | Unit | Rule |
| --- | --- | --- | --- |
| Saturation current | `IDSS` | mA | finite, `> 0` |
| Pinch-off voltage | `VP` | V | finite, `< 0` (N-channel) |
| Gate-source voltage | `VGS` | V | `<= VP` → cutoff; `VP < VGS <= 0` → Shockley; `> 0` → error |
| Supply voltage | `VDD` | V | finite, `> 0` |
| Drain resistor | `RD` | kΩ | finite, `>= 0` |
| Source resistor | `RS` | kΩ | finite, `>= 0` |

## Run 1 — Transfer Characteristic

Default values match Lab 05 Step 5: `IDSS = 8 mA`, `VP = -4 V`.
Optional arguments: `python transfer.py [IDSS(mA) VP(V)]`.

```bash
python transfer.py
```

Actual output:

```text
Transfer characteristic: 201 points, V_GS from -4.0 V to 0.0 V
I_D at V_GS = V_P = -4.0 V (cutoff): 0.00 mA
I_D at V_GS = -2.0 V: 2.00 mA
I_D at V_GS = 0 V (I_DSS): 8.00 mA
Saved plot: outputs/transfer_curve.png
```

The generated plot is committed at `outputs/transfer_curve.png`. Axes are
labelled `V_GS (V)` and `I_D (mA)`.

Change `IDSS` and rerun to see the curve change:

```bash
python transfer.py 10 -4
```

```text
Transfer characteristic: 201 points, V_GS from -4.0 V to 0.0 V
I_D at V_GS = V_P = -4.0 V (cutoff): 0.00 mA
I_D at V_GS = -2.0 V: 2.50 mA
I_D at V_GS = 0 V (I_DSS): 10.00 mA
Saved plot: outputs/transfer_curve.png
```

Invalid input is rejected:

```bash
python transfer.py 8 4
```

```text
Input error: V_P must be negative for an N-channel JFET (e.g. -4 V)
```

(exit code 1)

## Run 2 — Self-Bias Q-Point

Default values match Lab 05 Step 6: `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`,
`IDSS = 8 mA`, `VP = -4 V`.
Optional arguments: `python self_bias.py [VDD RD RS IDSS VP]`.

```bash
python self_bias.py
```

Actual output:

```text
N-channel JFET self-bias analysis (gate grounded, IG = 0 => VGS = -ID*RS)
VDD=15 V  RD=2 kOhm  RS=1 kOhm  IDSS=8 mA  VP=-4 V
IDQ  = 2.00 mA
VGSQ = -2.00 V
VDSQ = 9.00 V
SATURATION: VDSQ = 9.00 V >= VGSQ - VP = 2.00 V -> Shockley model valid
```

Change only `VDD` to `6 V` to see the warning when saturation assumptions
fail:

```bash
python self_bias.py 6 2 1 8 -4
```

```text
N-channel JFET self-bias analysis (gate grounded, IG = 0 => VGS = -ID*RS)
VDD=6 V  RD=2 kOhm  RS=1 kOhm  IDSS=8 mA  VP=-4 V
IDQ  = 2.00 mA
VGSQ = -2.00 V
VDSQ = 0.00 V
WARNING: ohmic region: VDSQ = 0.00 V < VGSQ - VP = 2.00 V -> saturation model does not apply; this Q-point is not valid
```

## Model

Shockley's equation in saturation (`VP < 0` for N-channel):

```text
I_D = I_DSS · (1 - V_GS / V_P)²      for V_P <= V_GS <= 0
I_D = 0                               for V_GS <= V_P (cutoff)
```

Self-bias circuit (gate grounded, `I_G ≈ 0`):

```text
V_GS = -I_D · R_S
V_DS = V_DD - I_D · (R_D + R_S)
```

Substituting gives a quadratic in `I_D`. Only the smaller root satisfies
`V_P <= V_GS <= 0`; it is evaluated with the rationalised form:

```text
I_DQ = 2·I_DSS / (2·I_DSS·k + 1 + √(4·I_DSS·k + 1)),   k = R_S / |V_P|
```

which also covers `R_S = 0`. The operating region is checked with
`V_DSQ >= V_GSQ - V_P`:

| Condition | Verdict |
| --- | --- |
| `V_DSQ < 0` | `WARNING` — negative `V_DSQ`, no valid operating point |
| `V_DSQ >= V_GSQ - V_P` | `SATURATION` — Shockley model valid |
| otherwise | `WARNING` — ohmic region, saturation model does not apply |

## Files

| File | Role |
| --- | --- |
| `transfer.py` | `validate_params`, `id_transfer`, `transfer_data`, `plot_transfer`, CLI `main` |
| `self_bias.py` | `BiasResult`, `solve_self_bias`, `format_report`, CLI `main` |
| `outputs/transfer_curve.png` | Transfer characteristic plot for `IDSS = 8 mA`, `VP = -4 V` |
| `docs/ideas.md` | Student brainstorm (Before AI) and AI review |
| `docs/design.md` | Problem statement, requirements, acceptance criteria, I/O contract, data flow and module roles |
| `docs/validation.md` | Hand calculations and J1–J6 observed results with PASS/FAIL |
| `tests/test_transfer.py`, `tests/test_self_bias.py` | Unit and CLI tests for the transfer and self-bias parts |

## Tests

```bash
python -m pytest -q
```

Expected result: `39 passed` — 19 tests for the transfer characteristic and
20 for the self-bias solver, covering Lab 05 cases J1–J6, input validation,
plot axis/units, and both CLIs.

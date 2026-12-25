# FET Bias & Q-Point Analyzer — Lab 06 (ENG29 2121)

Web application developed from the Lab 05 JFET Analyzer. It supports all nine
N-channel DC cases **EE01–EE09** (JFET, d-MOSFET, e-MOSFET) and recomputes every
Q-point, node voltage, status and chart from the current request inputs only.

## Run the Lab 06 web app

The web app uses **only the Python standard library** (no Flask/Node install):

```bash
python app.py
# open http://127.0.0.1:8000
```

Optional: `python app.py --port 8080`. Each input change sends a fresh
`POST /api/analyze` request; stale responses are ignored and invalid input
returns `Input Invalid` instead of a stale Q-point.

### Supported cases and default presets

| Case | Device | Bias | Default values |
| --- | --- | --- | --- |
| EE01 | JFET | Fixed | VDD=15, RD=2, RS=0, RG=1000, IDSS=8, VP=-4, VG=-1 |
| EE02 | JFET | Self-Bias | VDD=15, RD=2, RS=1, IDSS=8, VP=-4 |
| EE03 | JFET | Voltage-Divider | VDD=15, RD=1, RS=1, R1=400, R2=100, IDSS=8, VP=-4 |
| EE04 | d-MOSFET | Fixed | VDD=15, RD=0.5, RS=0, IDSS=8, VP=-4, VG=+1 |
| EE05 | d-MOSFET | Self-Bias | VDD=15, RD=2, RS=1, IDSS=8, VP=-4 |
| EE06 | d-MOSFET | Voltage-Divider | VDD=15, RD=0.5, RS=0.2, R1=400, R2=100, IDSS=8, VP=-4 |
| EE07 | e-MOSFET | Fixed | VDD=15, RD=2, RS=0, VT=2, K=1, VG=+4 |
| EE08 | e-MOSFET | Voltage-Divider | VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 |
| EE09 | e-MOSFET | Feedback | VDD=12, RD=2, RS=0, VT=2, K=1 (RG from Drain to Gate) |

Extra test buttons: **EE02 VDD=6 V (Warning)**, **EE07 VG<VT (Cutoff)** and
**EE01 VG>0 (Warning)**. Units are V, mA, kΩ and K in mA/V² (mA × kΩ = V);
all node voltages reference ground = 0 V. RG has no ideal DC effect because
IG ≈ 0 (in EE09 it is the Drain→Gate feedback resistor, so VG = VD).

### Architecture

| File | Role |
| --- | --- |
| `app.py` | Stdlib HTTP server: `/`, `/static/*`, `/api/presets`, `/api/analyze`, `/api/health` |
| `fet_analyzer.py` | Validation, transfer models, physical-root solver, region checks, equations and chart data |
| `static/index.html` | Lab 06 UI layout |
| `static/style.css` | Responsive engineering UI styling |
| `static/app.js` | Live API calls, dynamic inputs/presets, SVG schematic, two separate SVG charts |
| `tests/test_fet_analyzer.py` | `unittest` cases for EE01–EE09, cutoff, warnings, validation, fresh results and chart separation |

### Solver and guardrails

- JFET/d-MOSFET transfer: `ID = IDSS(1 - VGS/VP)^2`; cutoff at `VGS <= VP`.
  JFET requires `VP <= VGS <= 0`; positive VGS produces a WARNING (forward-biased
  gate). d-MOSFET allows positive VGS under the ideal model (enhancement note).
- e-MOSFET transfer: `ID = K(VGS - VT)^2` for `VGS > VT`; `VGS <= VT` is CUTOFF.
- Bias relation is written as `VGS = a - b*ID`: fixed `a=VG, b=0`; self
  `a=0, b=RS`; divider `a=VG,R2/(R1+R2), b=RS`; feedback `a=VDD, b=RD`.
  For `b>0`, a bracketed bisection over `(threshold, a)` finds the unique
  monotonic physical root; algebraic roots outside the physical interval are
  rejected. For `b=0`, VGS is direct. Node voltages use
  `VS=ID*RS`, `VD=VDD-ID*RD`, `VG=VGS+VS`, `VDS=VD-VS`.
- MODEL_VALID only when transfer/root checks and `VDS >= VGS - VP` (or
  `VGS - VT`) pass; otherwise WARNING or CUTOFF is returned and no success is
  claimed. Negative VDS and JFET positive VGS are explicit warnings.
- Charts are separate according to physics: VGS-axis transfer + bias line and
  VDS-axis DC drain load line, each with its own Q-point.
- `GET /api/presets` returns only static metadata; every computed number comes
  from the current `POST /api/analyze` body.

### Run Lab 06 tests

```bash
python -m unittest discover -s tests -p "test_fet_analyzer.py" -v
```

---

# Lab 05 legacy CLI — N-channel JFET Transfer & Self-Bias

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

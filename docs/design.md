# JFET Analyzer — Design (Lab 05)

## Problem Statement

A second-year Electrical Engineering student has to analyse an N-channel JFET
in the DC transfer and self-bias configuration by hand in Lab 05. The hand
calculation is easy to get wrong in units, in choosing the wrong quadratic
root, or by using the Shockley equation outside saturation. This project is a
small Python command-line tool that builds the transfer characteristic from
`I_DSS` and `V_P`, plots `I_D (mA)` against `V_GS (V)`, and solves the
self-bias Q-point with an explicit operating-region check. It lets the student
compare the program output with their hand calculation and immediately see a
warning when the saturation model does not apply.

## Functional Requirements

| ID | Requirement | Input | Output |
| --- | --- | --- | --- |
| FR-01 | Compute the transfer current using `I_D = I_DSS (1 - V_GS / V_P)^2` for `V_P <= V_GS <= 0`; treat `V_GS <= V_P` as cutoff; reject `V_GS > 0` and invalid parameters | `V_GS` (V), `I_DSS` (mA), `V_P` (V, negative) | `I_D` (mA) or `ValueError` |
| FR-02 | Generate transfer-curve samples with a loop over evenly spaced `V_GS` values from `V_P` to `0 V` and plot `I_D` vs `V_GS` with axis labels and units | `IDSS` (mA), `VP` (V) from the command line, defaults `8 mA` and `-4 V` | 201-point data lists; `outputs/transfer_curve.png` with axes `V_GS (V)` and `I_D (mA)` |
| FR-03 | Solve the N-channel JFET self-bias circuit (gate grounded, `I_G ≈ 0`, `V_GS = -I_D·R_S`) and select the physical root in `V_P <= V_GS <= 0` | `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS` (mA), `VP` (V, negative) | `IDQ` (mA), `VGSQ` (V), `VDSQ` (V), `VGSQ - VP` (V) |
| FR-04 | Check the saturation-model condition `VDS >= VGS - VP` and report the region truthfully | `BiasResult` from FR-03 | `SATURATION` success line, or `WARNING` for ohmic region, or `WARNING` for negative `V_DSQ` |
| FR-05 | Provide CLI entry points for both parts, with optional numeric arguments, Lab 05 defaults and plain error messages on invalid input | `python transfer.py [IDSS VP]`, `python self_bias.py [VDD RD RS IDSS VP]` | Printed summary/report, plot file, exit code `0` on success and `1` on input error |

## Non-functional Requirements

| ID | Requirement |
| --- | --- |
| NFR-01 | Units are explicit and consistent everywhere: volts (V), milliamps (mA), kilohms (kΩ). `mA × kΩ = V`, so Ohm's law and the bias line need no hidden conversion factors. Plot axes and reports show units. Console output uses ASCII `kOhm` for Windows compatibility. |
| NFR-02 | Invalid input is rejected, never silently clamped or turned into a fake result: non-finite values, `I_DSS <= 0`, `V_P >= 0`, `VDD <= 0`, `R_D < 0`, `R_S < 0` raise `ValueError` (or exit with `Input error: ...`). A Q-point outside saturation is always shown as `WARNING`, never as success. |
| NFR-03 | The code is small, deterministic and split into testable functions (model, data, plot, solver, report). The calculation uses the Python standard library; only `matplotlib` is needed for plotting, and `pytest` for tests. |
| NFR-04 | The project is reproducible from the README on Windows or Linux with Python 3.10+, no web framework, GUI or SPICE dependency, and no network access at runtime. |

## Acceptance Criteria

| ID | Input / Condition | Expected Behavior |
| --- | --- | --- |
| AC-01 (J1) | `I_DSS = 8 mA`, `V_P = -4 V`, `V_GS = 0 V` | `I_D = 8.00 mA` (`I_DSS`) |
| AC-02 (J2) | `I_DSS = 8 mA`, `V_P = -4 V`, `V_GS = -4 V` (and below) | Cutoff: `I_D = 0.00 mA` |
| AC-03 (J3) | `I_DSS = 8 mA`, `V_P = -4 V`, `V_GS = -2 V` | `I_D = 8 × (1 - (-2)/(-4))² = 2.00 mA` |
| AC-04 (J4) | `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`, `IDSS = 8 mA`, `VP = -4 V` | `IDQ = 2.00 mA`, `VGSQ = -2.00 V`, `VDSQ = 9.00 V`; `9.00 V >= 2.00 V` → `SATURATION` |
| AC-05 (J5) | Same as J4 but `VDD = 6 V` | `IDQ = 2.00 mA`, `VGSQ = -2.00 V`, `VDSQ = 0.00 V`; `0.00 V < 2.00 V` → `WARNING: ohmic region ... not valid` (no success line) |
| AC-06 (J6) | `V_P >= 0` (e.g. `+4 V`) or `V_GS > 0` | Rejected with an error message (`Input error: V_P must be negative ...` / `ValueError: V_GS must be <= 0 V ...`); CLI exits with code 1 |
| AC-07 | `python transfer.py 10 -4` (change `IDSS` from 8 to 10 mA) | Data and plot update: midpoint `I_D = 2.50 mA`, `V_GS = 0 V` → `10.00 mA`; `outputs/transfer_curve.png` is regenerated |

## Out-of-Scope

- P-channel JFET and MOSFET devices.
- AC small-signal analysis, transient analysis, temperature effects and
  parasitic/breakdown modelling.
- SPICE/ngspice simulation, web UI, Streamlit app, GUI or notebook front end.
- Plotting the Q-point on the transfer curve. The CLI plot is the transfer
  characteristic only; the self-bias Q-point is reported as text with units
  and a region verdict.
- Device parameter extraction from measurements.

## Input / Output Contract

Units are fixed to **V, mA, kΩ** for the whole project.

### Inputs

| Symbol | Meaning | Unit | Allowed range / rule |
| --- | --- | --- | --- |
| `I_DSS` (`IDSS`) | Drain saturation current at `V_GS = 0` | mA | finite, `> 0`; default `8` |
| `V_P` (`VP`) | Pinch-off voltage of the N-channel JFET | V | finite, `< 0`; default `-4` |
| `V_GS` | Gate-source voltage for the transfer model | V | finite; `V_GS <= V_P` → cutoff `0`; `V_P < V_GS <= 0` → Shockley; `V_GS > 0` → error (outside Lab scope) |
| `V_DD` (`VDD`) | Supply voltage | V | finite, `> 0`; default `15` |
| `R_D` (`RD`) | Drain resistor | kΩ | finite, `>= 0`; default `2` |
| `R_S` (`RS`) | Source resistor | kΩ | finite, `>= 0`; default `1` |

`R_G` is not an input: with `I_G ≈ 0`, the gate is at 0 V for any `R_G`.

### Outputs

- Transfer current `I_D` in mA; transfer samples: 201 `V_GS` values in V and
  matching `I_D` values in mA from `V_P` to `0 V`.
- Plot `outputs/transfer_curve.png` with x-axis `V_GS (V)` and y-axis
  `I_D (mA)`.
- `BiasResult`: `id_q_ma` (mA), `vgs_q_v` (V), `vds_q_v` (V),
  `sat_min_v = VGSQ - VP` (V), `region` in `{saturation, ohmic, invalid}`.
- Text report: values with units, then exactly one verdict line:
  - `SATURATION: ...` if `VDSQ >= VGSQ - VP`
  - `WARNING: ohmic region ... not valid` if `VDSQ < VGSQ - VP` and `VDSQ >= 0`
  - `WARNING: VDSQ = ... is negative ... no valid operating point` if `VDSQ < 0`

### When a Reliable Answer Cannot Be Given

- Invalid parameters or `V_GS > 0`: functions raise `ValueError`; CLIs print
  `Input error: ...` and exit with code 1. No plot or success line is produced.
- If `VDSQ < VGSQ - VP`, the Shockley saturation model assumptions fail; the
  program prints a `WARNING` and explicitly marks the Q-point as not valid.
- If `VDSQ < 0`, no valid DC operating point exists with those resistors; the
  program prints a `WARNING`.

## Architecture and Data Flow

```mermaid
flowchart TD
    IN["Input<br/>I_DSS · V_P · V_GS · V_DD · R_D · R_S<br/>(V, mA, kΩ)"]
    VAL["Validation<br/>finite values · physical ranges"]
    TM["Transfer Model<br/>I_D = I_DSS (1 − V_GS / V_P)²<br/>cutoff at V_GS ≤ V_P"]
    SOLVE["Self-Bias Solver<br/>V_GS = −I_D·R_S → Q-point<br/>check V_DS ≥ V_GS − V_P"]
    PLOT["Plot<br/>I_D (mA) vs V_GS (V)<br/>outputs/transfer_curve.png"]
    WARN["Warning<br/>invalid input error · ohmic · negative V_DS"]

    IN --> VAL
    VAL -- "valid" --> TM
    VAL -- "valid" --> SOLVE
    TM --> PLOT
    VAL -- "invalid" --> WARN
    SOLVE -- "not saturation" --> WARN
```

Invalid input stops before the transfer data/plot are produced. A valid input
reaches the transfer model (which produces the curve and plot) and the
self-bias solver (which produces the Q-point report). If the Q-point is ohmic
or has negative `V_DS`, the solver's report goes to the Warning path and no
success line is printed. An ohmic or negative-`V_DS` Q-point is **not** plotted
as a marker; only the transfer characteristic is drawn.

### Module Responsibilities

| Module / symbol | Inputs | Outputs / role |
| --- | --- | --- |
| `transfer.py :: validate_params(i_dss_ma, v_p)` | `I_DSS` (mA), `V_P` (V) | `None`; raises `ValueError` unless finite, `I_DSS > 0`, `V_P < 0`. Shared by `self_bias.py`. |
| `transfer.py :: id_transfer(vgs, i_dss_ma, v_p)` | `V_GS` (V), `I_DSS` (mA), `V_P` (V) | `I_D` (mA): cutoff `0.0` for `V_GS <= V_P`, Shockley for `V_P < V_GS <= 0`, `ValueError` otherwise. |
| `transfer.py :: transfer_data(i_dss_ma, v_p, n=201)` | `I_DSS` (mA), `V_P` (V), sample count `n` | `(vgs_values, id_values)` lists in V and mA, loop from `V_P` to `0`. |
| `transfer.py :: plot_transfer(i_dss_ma, v_p, out_path=None, n=201)` | `I_DSS` (mA), `V_P` (V), output PNG path (default `outputs/transfer_curve.png`), sample count | `matplotlib.Figure`; saves PNG with labelled axes and units. |
| `transfer.py :: main(argv=None)` | Optional `[IDSS VP]` strings; defaults `8`, `-4` | Parses arguments, calls data/plot, prints summary, exits 1 on input error. |
| `self_bias.py :: solve_self_bias(v_dd, r_d_kohm, r_s_kohm, i_dss_ma, v_p)` | `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS` (mA), `VP` (V, negative) | `BiasResult` (`IDQ`, `VGSQ`, `VDSQ`, `VGSQ - VP`, `region`); uses `k = RS/|VP|` and `IDQ = 2·IDSS / (2·IDSS·k + 1 + sqrt(4·IDSS·k + 1))` (physical root), then `VDSQ = VDD - IDQ·(RD + RS)`. Raises `ValueError` on invalid input. |
| `self_bias.py :: format_report(result)` | `BiasResult` | Text report with units and `SATURATION` / `WARNING` verdict. |
| `self_bias.py :: main(argv=None)` | Optional `[VDD RD RS IDSS VP]` strings; defaults `15, 2, 1, 8, -4` | Parses arguments, calls solver/report, prints report, exits 1 on input error. |
| `outputs/transfer_curve.png` | Generated by `transfer.py` | Transfer characteristic `I_D (mA)` vs `V_GS (V)` for Lab 05 default values (`IDSS = 8 mA`, `VP = -4 V`). |
| `tests/test_transfer.py`, `tests/test_self_bias.py` | Test cases J1–J6, validation and CLI behavior | `pytest` evidence for the acceptance criteria above. |

## Design Decision and Approval

**Design reviewed and approved by me.** I chose this two-module CLI structure
because the transfer model/plot and the self-bias solver can be run and tested
independently, both share one validation function, all values stay in
V / mA / kΩ with no hidden conversions, and the tool needs only the Python
standard library plus `matplotlib` — no web app or extra dependencies.

See `docs/validation.md` for the recorded J1–J6 runs and hand calculations.

# FET Bias Web App — Design

Date: 2026-12-15
Author: student (2nd-year EE), with reviewer support
Status: awaiting approval

## Intent

A single-screen web app that lets a student check the DC analysis of an
N-channel JFET self-bias circuit. The student types the device and resistor
values, and the app returns the Q-point, draws the transfer characteristic
with the Q-point marked, and shows the self-bias circuit schematic.

Why: the student's own lab work (Lab 5) is hand calculation. The app exists
to confirm those numbers and to make the graphical intersection visible, so
a mistake in the hand calculation shows up immediately.

Success: a student who has worked the problem by hand can type the same five
values, see the same Q-point, and either confirm their answer or find where
it went wrong. Fits inside one 3-hour lab session.

## Goals

- Solve the self-bias Q-point for an N-channel JFET using the Shockley model.
- Plot the transfer characteristic (I_D vs V_GS), the self-bias line, and the
  Q-point on the same axes.
- Draw the self-bias circuit schematic with the computed values annotated.
- Report V_GSQ, I_DQ, V_DSQ and state whether the Q-point is valid
  (saturation) or not (ohmic).
- Keep units consistent and visible everywhere.

## Non-goals

- Output characteristic (I_D vs V_DS) or DC load line — considered and cut.
- A step-by-step working panel (substituted equation, quadratic, both roots).
- Design mode (given a target Q-point, solve for R_S / R_D).
- Fixed bias, voltage-divider bias, p-channel devices, multiple devices.
- AC / small-signal analysis, gain, transconductance.
- Temperature effects, channel-length modulation, gate leakage, tolerances.
- Saving, exporting, comparing runs, user accounts, deployment.

## Anti-goals

- A confident-looking Q-point that is actually outside the model's validity
  region. Wrong is worse than absent.
- Any silent unit conversion. If the student cannot see the unit, it is a bug.
- A screen that requires reading the source code to understand the answer.

## Constraints

- Python 3.10+, Streamlit, Plotly, schemdraw, pytest.
- Must run locally with `streamlit run app.py` in one command.
- Whole build inside 3 hours.
- Single student, no prior Streamlit or schemdraw experience assumed.

## The physics

Shockley, N-channel, saturation region:

    I_D = I_DSS · (1 − V_GS / V_P)²        for V_P ≤ V_GS ≤ 0

Self-bias: the gate is returned to ground through R_G. The ideal JFET draws no
gate current, so there is no drop across R_G, V_G = 0, and

    V_GS = −I_D · R_S

Sign convention (decided): V_P is entered as a negative number, e.g. −4 V.
The equation above is used in exactly that form. A positive V_P is rejected
with a message explaining the convention.

Substituting the bias line into Shockley, with k = R_S / |V_P|:

    I_D = I_DSS · (1 − k · I_D)²
    I_DSS·k²·I_D² − (2·I_DSS·k + 1)·I_D + I_DSS = 0

The discriminant is 4·I_DSS·k + 1 > 0, so there are always two real roots, and
their product is 1/k². The physical root is the smaller one, because a valid
Q-point satisfies I_D·R_S = |V_GS| ≤ |V_P|, i.e. I_D ≤ 1/k:

    I_DQ = [ (2·I_DSS·k + 1) − √(4·I_DSS·k + 1) ] / (2·I_DSS·k²)

The larger root is spurious: it corresponds to a V_GS below V_P, outside the
domain where the Shockley curve exists. R_S = 0 is the limit case: I_DQ = I_DSS,
V_GSQ = 0.

Then:

    V_GSQ = −I_DQ · R_S
    V_DSQ = V_DD − I_DQ · (R_D + R_S)
    valid (saturation) iff V_DSQ ≥ V_GSQ − V_P

Units: V, mA, kΩ. mA × kΩ = V, so the bias line comes out in volts with no
conversion factor anywhere. Internally everything is SI; the display layer
converts once, at the edges.

## Approaches considered

1. **Streamlit + Plotly + schemdraw — chosen.** Pure Python, no HTML/CSS/JS.
   Re-runs on every input change, so the plot updates as the student types
   without any callback code. Plotly gives hover readout on the Q-point.
   schemdraw draws the circuit from Python so its labels can carry the
   computed values. Fits the 3 hours.
2. **Dash.** Same Plotly graphs, more layout control, but callbacks and nested
   layout dicts mean roughly 2–3× the code for one screen. No benefit here.
3. **Flask + Jinja + Plotly.js.** Most control, most plumbing; the 3 hours
   would go into web wiring instead of the JFET math.
4. Rejected: **Gradio** (rigid layout, awkward custom schematic),
   **Jupyter/Colab** (not a web app; "Web App" is in the project name).

## The app

One screen, top to bottom:

    ┌ FET Bias Web App ─────────────────────────────┐
    │ JFET   I_DSS [ 12.0 ] mA    V_P [ −4.0 ] V    │
    │ Bias   R_S   [  1.0 ] kΩ    R_D [  2.2 ] kΩ   │
    │        V_DD  [ 20.0 ] V                       │
    │                                               │
    │  ┌ transfer characteristic ─────────────────┐ │
    │  │  curve · bias line · Q-point             │ │
    │  └──────────────────────────────────────────┘ │
    │  ┌ self-bias circuit ───────────────────────┐ │
    │  │  schematic, values annotated             │ │
    │  └──────────────────────────────────────────┘ │
    │  V_GSQ −2.26 V · I_DQ 2.26 mA · V_DSQ 12.76 V │
    │  ✓ saturation                                  │
    └───────────────────────────────────────────────┘

### Inputs

| Field | Unit | Default | Validation |
|-------|------|---------|------------|
| I_DSS | mA | 12.0 | > 0 |
| V_P | V | −4.0 | < 0, else a sign-convention message |
| R_S | kΩ | 1.0 | ≥ 0 (0 is allowed, handled as the limit) |
| R_D | kΩ | 2.2 | ≥ 0 |
| V_DD | V | 20.0 | > 0 |

Invalid input: show the message, do not plot, do not show a Q-point.

### The plot

- X axis: V_GS from V_P to 0, labelled `V_GS (V)`, ticks readable.
- Y axis: I_D from 0 to 1.1·I_DSS, labelled `I_D (mA)`.
- Shockley curve: 300 points across [V_P, 0], solid.
- Self-bias line: V_GS = −I_D·R_S, drawn across the full visible range so the
  crossing is obvious, dashed, labelled with its equation.
- Q-point: filled marker, annotated with `V_GSQ` and `I_DQ`; thin dashed
  guide lines to both axes.
- Legend names both curves. Hover shows exact values.

### The schematic

N-channel JFET. V_DD rail at the top, R_D from rail to drain, R_S from source
to ground, and R_G from gate to ground.

R_G is drawn because the lab circuit has one, but it is not an input and does
not enter the solution: the ideal JFET draws no gate current, so the drop
across R_G is zero and V_G = 0 V. The drawing carries that note beside the part
(`I_G = 0 ⟹ V_G = 0 V`) so the student does not go looking for R_G in the
equation.

Annotated with V_DD, R_D, R_S, and the computed I_DQ, V_GSQ, V_DSQ (the computed
three only when the Q-point is valid). Drawn with schemdraw; if its JFET element
is unavailable, draw the symbol from primitives.

### When the Q-point is invalid

The model always produces a crossing; the circuit may not be able to realise
it. Both are shown, but never confused:

- **Plot:** the crossing is still drawn, because it is the honest answer of the
  model equations and hiding it teaches nothing. It is restyled as a hollow
  red marker labelled `not valid`, and the guide lines are dropped.
- **Schematic:** component values (V_DD, R_D, R_S) are always annotated.
  Computed currents and voltages are annotated only when the Q-point is valid.
  In the ohmic region I_DQ is not the real drain current, so printing it beside
  a real circuit would be the exact mistake the anti-goals forbid.
- **Results line:** numbers are still shown (they are what the model says),
  followed by the warning that explains why they do not apply.

### Results line

`V_GSQ`, `I_DQ`, `V_DSQ` to 2–3 significant figures, each with its unit, plus
one of:

- `✓ saturation: V_DSQ = 12.76 V ≥ V_GSQ − V_P = 1.74 V`
- `⚠ ohmic region: V_DSQ = 0.27 V < V_GSQ − V_P = 1.74 V — the Shockley
  model does not apply; this Q-point is not valid.`
- `⚠ V_DSQ is negative; no valid operating point with these resistors.`

## Files

    app.py              Streamlit UI: inputs, layout, results line
    jfet.py             solve_bias(...) -> QPoint; pure, no UI imports
    schematic.py        draw_circuit(...) -> schemdraw drawing
    tests/test_jfet.py  known-value checks
    requirements.txt
    README.md           what it is, how to run, the equations it uses

`solve_bias(i_dss, v_p, r_s, v_dd, r_d)` takes SI units (A, V, Ω) and returns
`I_DQ, V_GSQ, V_DSQ` plus a region verdict and the numbers behind the verdict.
The UI converts mA/kΩ at the edges only.

## Tests

| Case | Inputs (I_DSS mA, V_P V, R_S kΩ, R_D kΩ, V_DD V) | Expect |
|------|-----------------------------------------------|--------|
| textbook | 12, −4, 1, 2.2, 20 | I_DQ 2.263 mA, V_GSQ −2.263 V, V_DSQ 12.76 V, saturated |
| ohmic | 12, −4, 1, 3.3, 10 | I_DQ 2.263 mA, V_DSQ 0.27 V, ohmic warning |
| no R_S | 12, −4, 0, 2.2, 20 | I_DQ 12 mA, V_GSQ 0 V, V_DSQ −6.4 V, invalid |
| bad V_P | 12, +4, 1, 2.2, 20 | rejected by validation |

Also assert the self-consistency I_DQ·R_S = |V_GSQ| and that the chosen root is
the smaller one.

## Time budget (3 hours)

- 0:00–0:45 jfet.py + tests
- 0:45–1:45 app.py inputs, plot, results line
- 1:45–2:15 schematic.py
- 2:15–2:35 README + polish
- 2:35–3:00 buffer

## Left to the builder

- Exact widget labels and ordering; number formatting.
- Plot styling: colours, gridlines, annotation placement.
- Schematic aesthetics and component placement.
- Error-message wording.
- README structure.

## Decided

- UI language: English labels and English axis titles (L1). No Thai strings, no
  font work. The README may carry a short Thai introduction — builder's call.

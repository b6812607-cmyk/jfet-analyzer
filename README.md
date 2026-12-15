# FET Bias Web App

A one-screen Streamlit tool that solves the DC operating point of an
N-channel JFET in the **self-bias** configuration, plots the transfer
characteristic with the Q-point marked, and draws the matching schematic.
Built for a second-year EE lab (Lab 5) that has to fit in one 3-hour session.

แอปนี้คำนวณจุดทำงาน (Q-point) ของ JFET แบบ N-channel ในวงจร self-bias
ด้วยสมการ Shockley แล้ววาดกราฟ characteristic และวงจรให้อัตโนมัติ
กรอกค่า I_DSS, V_P, R_S, R_D และ V_DD แล้วอ่านผลได้ทันที

## Install and run

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app opens at <http://localhost:8501>.

## The model

Shockley's equation in saturation:

```
I_D = I_DSS · (1 - V_GS / V_P)²
```

The self-bias gate voltage, set by the source resistor:

```
V_GS = -I_D · R_S
```

Substituting one into the other gives a quadratic in `I_D`. Only the smaller
root is physical, and this app uses its rationalised closed form:

```
I_DQ = 2·I_DSS / (2·I_DSS·k + 1 + √(4·I_DSS·k + 1)),   k = R_S / |V_P|
```

which also covers `R_S = 0` without a special case. The drain voltage follows
from the loop: `V_DSQ = V_DD - I_DQ·(R_D + R_S)`.

The Shockley model only holds in **saturation**. The app checks
`V_DSQ ≥ V_GSQ − V_P` and reports one of three verdicts:

| Condition | Verdict |
| --- | --- |
| `V_DSQ < 0` | invalid — no operating point with these resistors |
| `V_DSQ ≥ V_GSQ − V_P` | saturation — the model applies |
| otherwise | ohmic — the model does not apply, Q-point not valid |

An invalid point is still plotted, but hollow red and labelled `not valid`;
the schematic then shows component values only, with no computed currents.

## Sign convention

`V_P` is the **pinch-off voltage of the N-channel JFET and is negative**
(typically −2 V to −8 V). Enter it as a negative number; a positive value is
rejected with a plain-English error, because it describes a P-channel device.

## Units

The whole app works in volts, milliamps and kilohms. Because
`mA × kΩ = V`, Ohm's law and the bias line need no scaling when you read
numbers off the screen.

| Quantity | Symbol | Unit |
| --- | --- | --- |
| Saturation current | `I_DSS` | mA |
| Pinch-off voltage | `V_P` | V (negative) |
| Source resistor | `R_S` | kΩ |
| Drain resistor | `R_D` | kΩ |
| Supply voltage | `V_DD` | V |
| Gate-source voltage | `V_GSQ` | V |
| Drain current | `I_DQ` | mA |
| Drain-source voltage | `V_DSQ` | V |

Internally the solver uses SI (A, V, Ω); conversion to mA and kΩ happens only
where values are shown — `app.py`, `report.py`, `plotting.py` and
`schematic.py` — never in the solver.

`R_G` is drawn in the schematic because it is part of the circuit, but it is
not an input: the gate current of a JFET is zero, so `I_G·R_G = 0` and the
gate sits at 0 V regardless of its value.

## Layout

| File | Role |
| --- | --- |
| `jfet.py` | `QPoint` dataclass, `solve_bias`, input validation |
| `report.py` | `format_results` — display strings and region verdict |
| `plotting.py` | `build_figure` — transfer characteristic with Q-point |
| `schematic.py` | `draw_circuit` — self-bias schematic |
| `app.py` | Streamlit widgets, unit conversion, layout |
| `tests/` | pytest suite, including Streamlit `AppTest` smoke tests |

## Tests

```bash
python -m pytest -q
```

# FET Bias Web App — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A one-screen Streamlit app that solves the N-channel JFET self-bias Q-point, plots the transfer characteristic with the Q-point marked, and draws the self-bias schematic with the computed values.

**Architecture:** Pure physics in `jfet.py` (SI units, no UI imports), a formatting layer in `report.py`, a Plotly builder in `plotting.py`, a schemdraw builder in `schematic.py`, and `app.py` as thin glue that converts mA/kΩ at the edges only. Every module except `app.py` is unit-tested without a browser.

**Tech Stack:** Python 3.10+, Streamlit, Plotly, schemdraw, pytest.

**Spec:** `docs/superpowers/specs/2026-12-15-fet-bias-web-app-design.md` (Thai: `...design.th.md`)

**ภาพรวมภาษาไทย:** งานแบ่งเป็น 4 ส่วน — (1) สมการและเทสต์ (2) กราฟ Plotly (3) ภาพวงจร schemdraw (4) หน้าจอ Streamlit + README แต่ละส่วนเขียนเทสต์ก่อนแล้วค่อยเขียนโค้ด จบด้วยการรันแอปจริงหนึ่งครั้ง

## Global Constraints

- Python 3.10+; run with `streamlit run app.py` from the repo root.
- Units: SI (A, V, Ω) inside `jfet.py`, `plotting.py`, `schematic.py`. mA and kΩ appear only at the UI edge (`app.py`) and in display strings.
- `V_P` must be negative. A positive value raises `ValueError` containing the word `negative`.
- Solve with the rationalised closed form, never the quadratic formula:
  `I_DQ = 2·I_DSS / (2·I_DSS·k + 1 + sqrt(4·I_DSS·k + 1))`, where `k = R_S / |V_P|`.
  This form needs no special case for `R_S = 0` (it returns `I_DSS`) and cannot select the spurious root.
- Region rule, in this order: `V_DSQ < 0` → `invalid`; `V_DSQ >= V_GSQ − V_P` → `saturation`; else → `ohmic`.
- UI strings are English only. Numbers: two decimal places, ASCII hyphen-minus for negatives.
- No Thai text, no fonts, no image export, no design mode.

## Review Focus

Inputs and conditions the spec implies but its tests would not otherwise cover. Each has a test in the task named.

1. **Non-physical inputs** (`I_DSS ≤ 0`, `R_S < 0`, `R_D < 0`, `V_DD ≤ 0`) — a student mistyping a negative resistor must get a message, not a traceback or a plot. Task 1.
2. **`R_S = 0`** — a legitimate lab case (gate shorted to source). Must return `I_DSS`, not divide by zero. Task 1.
3. **Q-point exactly at the saturation boundary** — `V_DSQ == V_GSQ − V_P` counts as saturated (`>=`, not `>`). Task 1.
4. **`V_DSQ < 0`** — must read `invalid`, not `ohmic`: the circuit cannot realise it at all. Task 1.
5. **Extreme but legal values** (`|V_P| = 1 mV`, `R_S = 1 MΩ`) — finite, in-range results, no overflow or negative current. Task 1.

---

## File Structure

```
jfet.py             QPoint + solve_bias + input validation. No imports beyond math/dataclasses.
report.py           format_results(q, v_p) -> (numbers_line, verdict_line). No Streamlit imports.
plotting.py         build_figure(i_dss, v_p, r_s, q) -> go.Figure. No Streamlit imports.
schematic.py        draw_circuit(v_dd, r_d, r_s, q) -> schemdraw.Drawing. q may be None.
app.py              Streamlit glue: widgets, validation message, plot, schematic, results.
tests/test_jfet.py
tests/test_report.py
tests/test_plotting.py
tests/test_schematic.py
tests/test_app.py   Optional: uses streamlit.testing.v1.AppTest.
requirements.txt
README.md
.gitignore
```

The spec bundles the figure into `app.py`; splitting it out keeps the figure testable without launching a browser.

---

### Task 1: Solver and validation

**Files:**
- Create: `jfet.py`, `tests/test_jfet.py`, `requirements.txt`, `.gitignore`

**Interfaces:**
- Consumes: nothing.
- Produces:
  ```python
  @dataclass(frozen=True)
  class QPoint:
      id_q: float          # A
      vgs_q: float         # V
      vds_q: float         # V
      sat_boundary: float  # V, equals vgs_q - v_p
      region: str          # "saturation" | "ohmic" | "invalid"

  def solve_bias(i_dss: float, v_p: float, r_s: float, v_dd: float, r_d: float) -> QPoint
  ```
  Raises `ValueError` with a plain-English message on any non-physical input.

- [ ] **Step 1: Create the project files that are not code**

`requirements.txt`:
```
streamlit>=1.28
plotly>=5.18
schemdraw>=0.17
pytest>=8.0
```

`.gitignore`:
```
__pycache__/
.pytest_cache/
.venv/
*.pyc
circuit*.png
```

- [ ] **Step 2: Write the failing tests**

`tests/test_jfet.py`:
```python
import pytest
from jfet import solve_bias

BASE = dict(i_dss=0.012, v_p=-4.0, r_s=1000.0, v_dd=20.0, r_d=2200.0)


def test_textbook_case():
    q = solve_bias(**BASE)
    assert q.id_q == pytest.approx(2.26297e-3, rel=1e-4)
    assert q.vgs_q == pytest.approx(-2.26297, rel=1e-4)
    assert q.vds_q == pytest.approx(12.7585, rel=1e-4)
    assert q.sat_boundary == pytest.approx(1.73703, rel=1e-4)
    assert q.region == "saturation"


def test_ohmic_region():
    q = solve_bias(**{**BASE, "v_dd": 10.0, "r_d": 3300.0})
    assert q.vds_q == pytest.approx(0.27025, rel=1e-4)
    assert q.region == "ohmic"


def test_saturation_boundary_is_inclusive():
    assert solve_bias(**{**BASE, "v_dd": 8.98}).region == "saturation"
    assert solve_bias(**{**BASE, "v_dd": 8.97}).region == "ohmic"


def test_rs_zero_is_the_limit():
    q = solve_bias(**{**BASE, "r_s": 0.0})
    assert q.id_q == pytest.approx(0.012, rel=1e-9)
    assert q.vgs_q == pytest.approx(0.0, abs=1e-12)
    assert q.vds_q == pytest.approx(-6.4, rel=1e-6)
    assert q.region == "invalid"


def test_positive_vp_rejected():
    with pytest.raises(ValueError, match="negative"):
        solve_bias(**{**BASE, "v_p": 4.0})


@pytest.mark.parametrize("override", [
    {"i_dss": 0.0}, {"i_dss": -0.01}, {"r_s": -1.0}, {"r_d": -1.0}, {"v_dd": 0.0},
])
def test_nonphysical_inputs_rejected(override):
    with pytest.raises(ValueError):
        solve_bias(**{**BASE, **override})


def test_self_bias_consistency():
    q = solve_bias(**BASE)
    assert q.id_q * 1000.0 == pytest.approx(abs(q.vgs_q), rel=1e-9)


@pytest.mark.parametrize("r_s", [0.0, 1.0, 47.0, 1000.0, 1e6])
def test_only_the_valid_root_is_used(r_s):
    q = solve_bias(**{**BASE, "r_s": r_s})
    assert 0.0 <= q.id_q <= 0.012 * (1 + 1e-12)
    assert q.vgs_q >= -4.0


def test_tiny_vp_stays_finite():
    q = solve_bias(**{**BASE, "v_p": -1e-3})
    assert 0.0 < q.id_q < 0.012
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `python -m pytest tests/test_jfet.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'jfet'`.

- [ ] **Step 4: Implement `jfet.py`**

Use the rationalised closed form from Global Constraints. Convert `v_p` to a magnitude with `k = r_s / abs(v_p)`; no branch for `r_s == 0` is needed or wanted. Validate before computing, in this order and with these messages:

```python
raise ValueError("I_DSS must be greater than zero")
raise ValueError("V_P must be negative for an N-channel JFET (e.g. -4 V)")
raise ValueError("R_S must not be negative")
raise ValueError("R_D must not be negative")
raise ValueError("V_DD must be greater than zero")
```

Then `vgs_q = -id_q * r_s`, `vds_q = v_dd - id_q * (r_d + r_s)`, `sat_boundary = vgs_q - v_p`, and the region rule from Global Constraints.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `python -m pytest tests/test_jfet.py -q`
Expected: 17 passed (the parametrised cases count individually).

- [ ] **Step 6: Commit**

```bash
git add jfet.py tests/test_jfet.py requirements.txt .gitignore
git commit -m "feat: solve N-channel JFET self-bias Q-point"
```

---

### Task 2: Result formatting

**Files:**
- Create: `report.py`, `tests/test_report.py`

**Interfaces:**
- Consumes: `QPoint` from `jfet`.
- Produces: `format_results(q: QPoint, v_p: float) -> tuple[str, str]` returning `(numbers_line, verdict_line)`. The verdict is one of exactly three strings, chosen by `q.region`.

- [ ] **Step 1: Write the failing tests**

`tests/test_report.py`:
```python
from jfet import solve_bias
from report import format_results

BASE = dict(i_dss=0.012, v_p=-4.0, r_s=1000.0, v_dd=20.0, r_d=2200.0)


def test_saturation():
    numbers, verdict = format_results(solve_bias(**BASE), -4.0)
    assert numbers == "V_GSQ = -2.26 V · I_DQ = 2.26 mA · V_DSQ = 12.76 V"
    assert verdict == "✓ saturation: V_DSQ = 12.76 V ≥ V_GSQ - V_P = 1.74 V"


def test_ohmic():
    q = solve_bias(**{**BASE, "v_dd": 10.0, "r_d": 3300.0})
    numbers, verdict = format_results(q, -4.0)
    assert numbers == "V_GSQ = -2.26 V · I_DQ = 2.26 mA · V_DSQ = 0.27 V"
    assert verdict == (
        "⚠ ohmic region: V_DSQ = 0.27 V < V_GSQ - V_P = 1.74 V "
        "— the Shockley model does not apply; this Q-point is not valid."
    )


def test_negative_vds():
    q = solve_bias(**{**BASE, "r_s": 0.0})
    numbers, verdict = format_results(q, -4.0)
    assert numbers == "V_GSQ = 0.00 V · I_DQ = 12.00 mA · V_DSQ = -6.40 V"
    assert verdict == (
        "⚠ V_DSQ = -6.40 V is negative; no valid operating point with these resistors."
    )
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_report.py -q`
Expected: `ModuleNotFoundError: No module named 'report'`.

- [ ] **Step 3: Implement `report.py`**

Two f-strings, two decimal places, `q.id_q * 1000` for mA, `q.sat_boundary` for the boundary value, and a three-way branch on `q.region`. Return the strings; do not print.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest tests/test_report.py -q`
Expected: 3 passed.

- [ ] **Step 5: Commit**

```bash
git add report.py tests/test_report.py
git commit -m "feat: format Q-point results and region verdict"
```

---

### Task 3: Transfer characteristic figure

**Files:**
- Create: `plotting.py`, `tests/test_plotting.py`

**Interfaces:**
- Consumes: `QPoint` from `jfet`.
- Produces: `build_figure(i_dss: float, v_p: float, r_s: float, q: QPoint) -> go.Figure` with exactly three traces, in this order: Shockley curve, self-bias line, Q-point marker. Y values in mA, X values in V.

- [ ] **Step 1: Write the failing tests**

`tests/test_plotting.py`:
```python
import pytest
from jfet import solve_bias
from plotting import build_figure

BASE = dict(i_dss=0.012, v_p=-4.0, r_s=1000.0, v_dd=20.0, r_d=2200.0)


def _fig(**override):
    args = {**BASE, **override}
    q = solve_bias(**args)
    return build_figure(args["i_dss"], args["v_p"], args["r_s"], q), q


def test_curve_spans_vp_to_zero():
    fig, _ = _fig()
    curve = fig.data[0]
    assert len(curve.x) == 300
    assert curve.x[0] == pytest.approx(-4.0)
    assert curve.x[-1] == pytest.approx(0.0)
    assert curve.y[0] == pytest.approx(0.0)
    assert curve.y[-1] == pytest.approx(12.0, rel=1e-6)


def test_bias_line_spans_the_axes():
    fig, _ = _fig()
    line = fig.data[1]
    assert line.x[0] == pytest.approx(0.0)
    assert line.y[0] == pytest.approx(0.0)
    assert line.x[-1] == pytest.approx(-4.0)
    assert line.y[-1] == pytest.approx(4.0)  # |V_P| / R_S, in mA


def test_q_marker_sits_on_the_q_point():
    fig, q = _fig()
    marker = fig.data[2]
    assert marker.x[0] == pytest.approx(q.vgs_q)
    assert marker.y[0] == pytest.approx(q.id_q * 1000)
    assert marker.marker.symbol == "circle"


def test_axis_ranges():
    fig, _ = _fig()
    assert fig.layout.xaxis.range[0] == pytest.approx(-4.0)
    assert fig.layout.xaxis.range[1] == pytest.approx(0.0)
    assert fig.layout.yaxis.range[0] == pytest.approx(0.0)
    assert fig.layout.yaxis.range[1] == pytest.approx(13.2)


def test_invalid_q_is_hollow_and_labelled():
    fig, _ = _fig(v_dd=10.0, r_d=3300.0)
    marker = fig.data[2]
    assert marker.marker.symbol == "circle-open"
    assert any("not valid" in (a.text or "") for a in fig.layout.annotations)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest tests/test_plotting.py -q`
Expected: `ModuleNotFoundError: No module named 'plotting'`.

- [ ] **Step 3: Implement `plotting.py`**

300 points from `v_p` to 0 with `numpy.linspace`; `I_D = I_DSS(1 − V_GS/V_P)²` in mA. Bias line from `(0, 0)` to `(v_p, abs(v_p)/r_s × 1000)` in mA, dashed. Marker: `circle` when `q.region == "saturation"`, otherwise `circle-open` in red plus a `not valid` annotation near the marker; omit the guide lines in that case. Set `xaxis.range = (v_p, 0)`, `yaxis.range = (0, 1.1 * i_dss * 1000)`, axis titles `V_GS (V)` and `I_D (mA)`, legend on.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest tests/test_plotting.py -q`
Expected: 5 passed.

- [ ] **Step 5: Commit**

```bash
git add plotting.py tests/test_plotting.py
git commit -m "feat: build transfer characteristic figure with Q-point"
```

---

### Task 4: Self-bias schematic

**Files:**
- Create: `schematic.py`, `tests/test_schematic.py`

**Interfaces:**
- Consumes: `QPoint` from `jfet`.
- Produces: `draw_circuit(v_dd: float, r_d: float, r_s: float, q: QPoint | None) -> schemdraw.Drawing`. Inputs in SI, labels in V and kΩ. `q=None` draws component values only; a `QPoint` draws the computed values as well (the caller passes `None` unless the region is `saturation`).

- [ ] **Step 1: Check what the installed schemdraw provides**

Run: `python -c "import schemdraw.elements as elm; print(hasattr(elm, 'JFet'))"`
Note the answer; if `False`, use the fallback symbol in Step 3.

- [ ] **Step 2: Write the failing tests**

`tests/test_schematic.py`:
```python
from jfet import solve_bias
from schematic import draw_circuit

BASE = dict(i_dss=0.012, v_p=-4.0, r_s=1000.0, v_dd=20.0, r_d=2200.0)


def test_draws_with_computed_values(tmp_path):
    q = solve_bias(**BASE)
    out = tmp_path / "with_q.png"
    draw_circuit(20.0, 2200.0, 1000.0, q).save(str(out), dpi=150)
    assert out.stat().st_size > 1000


def test_draws_without_computed_values(tmp_path):
    out = tmp_path / "without_q.png"
    draw_circuit(20.0, 2200.0, 1000.0, None).save(str(out), dpi=150)
    assert out.stat().st_size > 1000
```

- [ ] **Step 3: Implement `schematic.py`**

Layout: V_DD rail at the top, `R_D` from rail to the drain, the JFET, `R_S` from source to ground, `R_G` from gate to the ground rail. Label `R_D` and `R_S` in kΩ with one decimal, `V_DD` in V, and `R_G` as `R_G` with the note `I_G = 0 => V_G = 0 V` beside it.

If `elm.JFet` is unavailable, draw the symbol from primitives: a vertical channel line, a gate bar offset from it with an arrow pointing in, and source/drain leads off the channel at the top and bottom.

When `q` is not `None`, annotate `I_DQ`, `V_GSQ`, `V_DSQ` with the same two-decimal formatting as `report.py`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest tests/test_schematic.py -q`
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add schematic.py tests/test_schematic.py
git commit -m "feat: draw self-bias circuit with RG and computed values"
```

---

### Task 5: Streamlit screen, README, end-to-end check

**Files:**
- Create: `app.py`, `tests/test_app.py`, `README.md`
- Modify: none

**Interfaces:**
- Consumes: `solve_bias`/`QPoint`, `format_results`, `build_figure`, `draw_circuit`.
- Produces: the running app.

- [ ] **Step 1: Write the failing test**

`tests/test_app.py`:
```python
from streamlit.testing.v1 import AppTest


def test_positive_vp_shows_an_error():
    at = AppTest.from_file("app.py").run()
    # widget order: I_DSS, V_P, R_S, R_D, V_DD
    at.number_input[1].set_value(4.0).run()
    assert at.error
    # and no stale Q-point from the previous run
    assert not any("V_GSQ" in m.value for m in at.markdown)
```

If `streamlit.testing.v1` is missing in the installed version, delete this file and verify Step 4 by eye instead — say so in the commit message.

- [ ] **Step 2: Run it to verify it fails**

Run: `python -m pytest tests/test_app.py -q`
Expected: FAIL, `app.py` not found or raises.

- [ ] **Step 3: Implement `app.py`**

`st.set_page_config(page_title="FET Bias Web App", layout="centered")`. Title, then five `st.number_input` widgets in the order above with units in the label and the defaults from the spec (12.0, −4.0, 1.0, 2.2, 20.0). Convert mA → A and kΩ → Ω at this boundary only.

```python
try:
    q = solve_bias(i_dss=a, v_p=v_p, r_s=r_s, v_dd=v_dd, r_d=r_d)
except ValueError as exc:
    st.error(str(exc))
    st.stop()
```

Then `numbers, verdict = format_results(q, v_p)`, `st.plotly_chart(build_figure(...), use_container_width=True)`, the schematic saved to a temporary PNG and shown with `st.image`, then `st.markdown(numbers)` and `st.markdown(verdict)`.

- [ ] **Step 4: Run the app and check it by eye**

Run: `python -m pytest -q` (all tests), then `streamlit run app.py` in a background terminal and open `http://localhost:8501`.
Check, in order: defaults give 2.26 mA / 12.76 V and a green-ticked saturation line; `R_D = 3.3`, `V_DD = 10` gives the ohmic warning with a hollow marker; `V_P = 4` shows the sign-convention error and no plot; `R_S = 0` gives the negative-V_DS warning. Note the schematic shows `R_G`.

- [ ] **Step 5: Write `README.md`**

What the app is, `pip install -r requirements.txt`, `streamlit run app.py`, the two equations, the sign convention for `V_P`, the units table (V / mA / kΩ, mA × kΩ = V), and a short Thai introduction paragraph.

- [ ] **Step 6: Commit**

```bash
git add app.py tests/test_app.py README.md
git commit -m "feat: Streamlit screen wiring, README, end-to-end check"
```

---

## Verification

- `python -m pytest -q` — all tests pass.
- `streamlit run app.py` — the four cases in Task 5 Step 4 behave as described.
- Screenshot of the default case kept for the lab report (optional).

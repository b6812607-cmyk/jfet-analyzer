# Ideas — JFET Analyzer (Lab 05)

## Before AI

**Who will use it?** Second-year Electrical Engineering students (including me)
who are solving the Lab 05 N-channel JFET transfer and self-bias problem by
hand and want to check their work.

**What problem does it solve?** Hand calculation of the Shockley equation and
the self-bias Q-point is easy to get wrong: unit mixing (mA/kΩ vs A/Ω),
picking the wrong quadratic root, or using the saturation equation when the
transistor is actually in the ohmic region. A small program can show the
transfer curve and compute the Q-point quickly so I can compare it with my
own calculation.

**What inputs must it take?**
- Transfer: `IDSS` (mA), `VP` (V, negative), and `VGS` (V) over the range `VP` to `0`.
- Self-bias: `VDD` (V), `RD` (kΩ), `RS` (kΩ), `IDSS` (mA), `VP` (V, negative).

**What must it show?**
- Transfer current `ID` in mA and a plot of `ID (mA)` vs `VGS (V)` with labelled axes and units.
- Self-bias Q-point `IDQ` (mA), `VGSQ` (V), `VDSQ` (V) and an operating-region status (saturation or warning).
- Clear error messages when inputs are invalid.

**Engineering things to watch out for:**
- `VP` is negative for an N-channel JFET; `VGS <= VP` is cutoff (ID ≈ 0), and `VGS > 0` is outside this lab's scope.
- Shockley's equation is only valid in saturation; must check `VDS >= VGS - VP`.
- In self-bias the gate is grounded and `IG ≈ 0`, so `VGS = -ID·RS`; the quadratic has two roots and only the one in `VP <= VGS <= 0` is physical.
- Keep units consistent: V, mA, kΩ (so `mA × kΩ = V`), never mix with A/Ω without converting.

**My project scope (drafted before AI):**

- **Project name:** JFET Analyzer — N-channel JFET transfer and self-bias CLI.
- **Problem statement:** I need a small, reproducible Python tool for Lab 05 that computes the N-channel JFET transfer characteristic and the DC self-bias Q-point. The tool should plot the transfer curve with units, report the Q-point, and warn when the saturation model assumptions fail instead of pretending the result is valid. It is for checking my hand calculations, not for general circuit simulation.
- **Minimum features for today:**
  1. Shockley transfer calculation with cutoff and input validation.
  2. Transfer data loop/array from `VP` to `0 V` and a saved plot with labelled units.
  3. Self-bias solver using `VGS = -ID·RS`, selecting the physical root, computing `IDQ`, `VGSQ`, `VDSQ`.
  4. Saturation check `VDS >= VGS - VP` with a clear `WARNING` when it fails.
  5. README with install/run commands and a validation document with test cases.
- **Out-of-scope:** P-channel or MOSFET, AC/transient analysis, SPICE, web app, GUI, notebook, plotting the Q-point on the transfer graph, parameter extraction from measurements.
- **Why this scope:** Lab 05 is a single 3-hour session and only covers DC transfer plus DC self-bias for one N-channel JFET. Keeping it to a small CLI in two modules makes it possible to finish, test each part separately, and check every number by hand.

## AI Review

1. **Suggestion: split the code into `transfer.py` and `self_bias.py`, with
   `self_bias.py` importing `validate_params` from `transfer.py`.**
   - Decision: **Accepted.**
   - Reason: The lab asks us to build the transfer model first and add
     self-bias later. Separate modules let me run and test each part on its
     own, and sharing one validation function avoids inconsistent rules
     between the transfer and self-bias input checks.

2. **Suggestion: solve the self-bias quadratic with the rationalised closed
   form `IDQ = 2·IDSS / (2·IDSS·k + 1 + sqrt(4·IDSS·k + 1))` where
   `k = RS/|VP|`, instead of bisection.**
   - Decision: **Accepted.**
   - Reason: The lab allows "bisection or another explainable method". The
     closed form comes directly from the quadratic and always picks the
     smaller root, which is the one in `VP <= VGS <= 0`. It also handles
     `RS = 0` without a special case, and the code stays short and easy to
     verify with hand calculations.

3. **Suggestion: reject `VGS > 0` with an error instead of clamping it to
   `0 V` or extrapolating the Shockley equation.**
   - Decision: **Accepted.**
   - Reason: The lab explicitly says `VGS > 0` is outside the scope and that
     the equation must not be used blindly outside its range. An error message
     makes the model limit visible to the user; clamping would silently give
     a wrong-looking answer.

4. **Suggestion: also plot the self-bias Q-point on the transfer curve in the
   same figure.**
   - Decision: **Rejected (for this lab).**
   - Reason: The lab scope is a simple transfer-curve plot and a CLI Q-point
     report; adding a second load-line/Q-point plot increases work and risk
     within the 3-hour session. The Q-point is already checked numerically by
     hand and by the validation cases.

5. **Suggestion: build a small web interface with Streamlit so inputs are
   easier to change.**
   - Decision: **Rejected.**
   - Reason: The lab says a web app is not required ("Do not add a web app"),
     and extra dependencies would make the project heavier without improving
     the physics verification. Optional CLI arguments are enough to change
     `IDSS`, `VP`, `VDD`, `RD`, `RS` and rerun.

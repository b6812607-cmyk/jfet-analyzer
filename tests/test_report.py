from jfet import solve_bias
from report import format_results

BASE = dict(i_dss=0.012, v_p=-4.0, r_s=1000.0, v_dd=20.0, r_d=2200.0)


def test_saturation():
    numbers, verdict = format_results(solve_bias(**BASE))
    assert numbers == "V_GSQ = -2.26 V · I_DQ = 2.26 mA · V_DSQ = 12.76 V"
    assert verdict == "✓ saturation: V_DSQ = 12.76 V ≥ V_GSQ - V_P = 1.74 V"


def test_ohmic():
    q = solve_bias(**{**BASE, "v_dd": 10.0, "r_d": 3300.0})
    numbers, verdict = format_results(q)
    assert numbers == "V_GSQ = -2.26 V · I_DQ = 2.26 mA · V_DSQ = 0.27 V"
    assert verdict == (
        "⚠ ohmic region: V_DSQ = 0.27 V < V_GSQ - V_P = 1.74 V "
        "— the Shockley model does not apply; this Q-point is not valid."
    )


def test_negative_vds():
    q = solve_bias(**{**BASE, "r_s": 0.0})
    numbers, verdict = format_results(q)
    assert numbers == "V_GSQ = 0.00 V · I_DQ = 12.00 mA · V_DSQ = -6.40 V"
    assert verdict == (
        "⚠ V_DSQ = -6.40 V is negative; no valid operating point with these resistors."
    )

import math

import pytest

from self_bias import format_report, main, solve_self_bias

BASE = dict(v_dd=20.0, r_d_kohm=2.2, r_s_kohm=1.0, i_dss_ma=12.0, v_p=-4.0)


def test_textbook_case_is_saturated():
    r = solve_self_bias(**BASE)
    assert r.id_q_ma == pytest.approx(2.26297, rel=1e-4)
    assert r.vgs_q_v == pytest.approx(-2.26297, rel=1e-4)
    assert r.vds_q_v == pytest.approx(12.7585, rel=1e-4)
    assert r.sat_min_v == pytest.approx(1.73703, rel=1e-4)
    assert r.region == "saturation"


def test_ohmic_case_warns():
    r = solve_self_bias(**{**BASE, "v_dd": 10.0, "r_d_kohm": 3.3})
    assert r.vds_q_v == pytest.approx(0.269247, rel=1e-4)
    assert r.region == "ohmic"
    text = format_report(r)
    assert "WARNING" in text
    assert "ohmic" in text
    assert "SATURATION" not in text


def test_negative_vds_warns():
    r = solve_self_bias(**{**BASE, "r_s_kohm": 0.0})
    assert r.id_q_ma == pytest.approx(12.0)
    assert r.vgs_q_v == 0.0
    assert r.vds_q_v == pytest.approx(-6.4)
    assert r.region == "invalid"
    text = format_report(r)
    assert "WARNING" in text
    assert "negative" in text


def test_saturation_boundary_is_inclusive():
    assert solve_self_bias(**{**BASE, "v_dd": 8.98}).region == "saturation"
    assert solve_self_bias(**{**BASE, "v_dd": 8.97}).region == "ohmic"


@pytest.mark.parametrize("override", [
    {"v_p": 4.0}, {"i_dss_ma": 0.0}, {"i_dss_ma": -1.0},
    {"r_s_kohm": -1.0}, {"r_d_kohm": -1.0}, {"v_dd": 0.0},
    {"v_dd": math.nan}, {"v_p": math.nan},
])
def test_invalid_inputs_rejected(override):
    with pytest.raises(ValueError):
        solve_self_bias(**{**BASE, **override})


@pytest.mark.parametrize("r_s_kohm", [0.0, 0.01, 1.0, 10.0])
def test_physical_root_is_within_valid_range(r_s_kohm):
    r = solve_self_bias(**{**BASE, "r_s_kohm": r_s_kohm})
    assert -4.0 <= r.vgs_q_v <= 0.0
    assert 0.0 <= r.id_q_ma <= 12.0 * (1 + 1e-12)
    # V_GS = -I_D * R_S holds with V in V, I in mA, R in kOhm
    assert r.vgs_q_v == pytest.approx(-r.id_q_ma * r_s_kohm, abs=1e-12)


def test_report_shows_values_with_units_and_success_line():
    text = format_report(solve_self_bias(**BASE))
    assert "IDQ  = 2.26 mA" in text
    assert "VGSQ = -2.26 V" in text
    assert "VDSQ = 12.76 V" in text
    assert "SATURATION" in text
    assert "WARNING" not in text


def test_cli_defaults_print_analysis(capsys):
    main([])
    out = capsys.readouterr().out
    assert "VDD=15 V  RD=2 kOhm  RS=1 kOhm  IDSS=8 mA  VP=-4 V" in out
    assert "IDQ  = 2.00 mA" in out
    assert "VGSQ = -2.00 V" in out
    assert "VDSQ = 9.00 V" in out
    assert "SATURATION" in out


def test_cli_accepts_five_arguments_and_warns(capsys):
    main(["6", "2", "1", "8", "-4"])
    out = capsys.readouterr().out
    assert "VDSQ = 0.00 V" in out
    assert "WARNING" in out


def test_cli_rejects_bad_vp(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["20", "2.2", "1", "12", "4"])
    assert "V_P must be negative" in str(exc.value)

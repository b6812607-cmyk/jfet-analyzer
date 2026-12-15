import math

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
    assert q.vds_q == pytest.approx(0.269247, rel=1e-4)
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


def test_shorted_source_gives_positive_zero_gate_voltage():
    q = solve_bias(**{**BASE, "r_s": 0.0})
    assert math.copysign(1.0, q.vgs_q) > 0

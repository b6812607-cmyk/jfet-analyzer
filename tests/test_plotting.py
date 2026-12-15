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


@pytest.mark.parametrize("override, region", [
    ({"v_dd": 10.0, "r_d": 3300.0}, "ohmic"),
    ({"r_s": 0.0}, "invalid"),
])
def test_invalid_q_is_hollow_and_has_no_guide_lines(override, region):
    fig, q = _fig(**override)
    assert q.region == region
    marker = fig.data[2]
    assert marker.marker.symbol == "circle-open"
    assert marker.marker.color == "#d62728"
    # Guide lines would imply the unphysical point is a real answer.
    assert len(fig.layout.shapes) == 0
    assert [a.text for a in fig.layout.annotations] == ["not valid"]


def test_valid_q_gets_guide_lines():
    fig, _ = _fig()
    assert len(fig.layout.shapes) == 2

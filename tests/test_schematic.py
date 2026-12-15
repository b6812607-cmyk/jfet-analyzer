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


def _labels(drawing):
    """Collect the text a reader sees: schemdraw stores it per element."""
    return [lbl.label for el in drawing.elements
            for lbl in (getattr(el, "_userlabels", None) or [])]


def test_rg_is_drawn_with_the_gate_current_note():
    # R_G is part of the circuit and must stay visible, though it is not an
    # input and never changes the operating point.
    labels = _labels(draw_circuit(20.0, 2200.0, 1000.0, None))
    assert "R_G" in labels
    assert "I_G = 0 => V_G = 0 V" in labels


def test_computed_values_appear_only_with_a_q_point():
    # An ohmic or invalid point passes q=None: those currents are not what
    # the real circuit carries, so the schematic must not print them.
    q = solve_bias(**BASE)
    without_q = _labels(draw_circuit(20.0, 2200.0, 1000.0, None))
    with_q = _labels(draw_circuit(20.0, 2200.0, 1000.0, q))
    assert not any("I_DQ" in text for text in without_q)
    assert any("I_DQ = 2.26 mA" in text for text in with_q)
    assert any("V_DSQ = 12.76 V" in text for text in with_q)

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

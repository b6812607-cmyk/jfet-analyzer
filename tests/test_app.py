from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_positive_vp_shows_an_error():
    at = AppTest.from_file(APP).run()
    # widget order: I_DSS, V_P, R_S, R_D, V_DD
    at.number_input[1].set_value(4.0).run()
    assert at.error
    # and no stale Q-point from the previous run
    assert not any("V_GSQ" in m.value for m in at.markdown)


def test_default_case_shows_the_q_point():
    at = AppTest.from_file(APP).run()
    text = " ".join(m.value for m in at.markdown)
    assert "2.26" in text
    assert "12.76" in text

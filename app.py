"""FET Bias Web App — the Streamlit screen.

Thin glue: widgets in, four pure modules out. Unit conversion (mA, kΩ) happens
here and nowhere else.
"""

import tempfile
from pathlib import Path

import streamlit as st

from jfet import solve_bias
from plotting import build_figure
from report import format_results
from schematic import draw_circuit

st.set_page_config(page_title="FET Bias Web App", layout="centered")
st.title("FET Bias Web App")
st.caption("N-channel JFET · self-bias · Shockley model")

left, right = st.columns(2)
with left:
    st.subheader("JFET")
    i_dss_ma = st.number_input("I_DSS (mA)", value=12.0, min_value=0.001,
                               step=0.5, format="%.2f")
    v_p = st.number_input("V_P (V, negative)", value=-4.0, step=0.5,
                          format="%.2f")
with right:
    st.subheader("Bias network")
    r_s_kohm = st.number_input("R_S (kΩ)", value=1.0, min_value=0.0,
                               step=0.1, format="%.2f")
    r_d_kohm = st.number_input("R_D (kΩ)", value=2.2, min_value=0.0,
                               step=0.1, format="%.2f")
    v_dd = st.number_input("V_DD (V)", value=20.0, min_value=0.1, step=1.0,
                           format="%.1f")

# The only place mA and kΩ become SI.
i_dss = i_dss_ma / 1000.0
r_s = r_s_kohm * 1000.0
r_d = r_d_kohm * 1000.0

try:
    q = solve_bias(i_dss=i_dss, v_p=v_p, r_s=r_s, v_dd=v_dd, r_d=r_d)
except ValueError as exc:
    st.error(str(exc))
    st.stop()

st.plotly_chart(build_figure(i_dss, v_p, r_s, q))

circuit_png = Path(tempfile.NamedTemporaryFile(suffix=".png", delete=False).name)
draw_circuit(v_dd, r_d, r_s,
             q if q.region == "saturation" else None).save(str(circuit_png), dpi=150)
st.image(str(circuit_png), caption="Self-bias circuit")
circuit_png.unlink(missing_ok=True)

numbers, verdict = format_results(q)
st.markdown(numbers)
if q.region == "saturation":
    st.success(verdict)
elif q.region == "ohmic":
    st.warning(verdict)
else:
    st.error(verdict)

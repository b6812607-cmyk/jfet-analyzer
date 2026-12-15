"""Transfer-characteristic figure: Shockley curve, self-bias line, Q-point."""

import numpy as np
import plotly.graph_objects as go

from jfet import QPoint


def build_figure(i_dss: float, v_p: float, r_s: float, q: QPoint) -> go.Figure:
    """Return the I_D vs V_GS plot, in V and mA, with the Q-point marked."""
    id_ss_ma = i_dss * 1000.0

    vgs = np.linspace(v_p, 0.0, 300)
    id_ma = id_ss_ma * (1.0 - vgs / v_p) ** 2

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=vgs, y=id_ma, mode="lines", name="Shockley curve",
    ))

    # V_GS = -I_D R_S runs from the origin up to (V_P, |V_P|/R_S). A shorted
    # source makes it the vertical line V_GS = 0.
    if r_s > 0:
        line_x = [0.0, v_p]
        line_y = [0.0, abs(v_p) / r_s * 1000.0]
    else:
        line_x = [0.0, 0.0]
        line_y = [0.0, id_ss_ma]
    fig.add_trace(go.Scatter(
        x=line_x, y=line_y, mode="lines", name="self-bias line V_GS = -I_D·R_S",
        line=dict(dash="dash", color="#ff7f0e"),
    ))

    valid = q.region == "saturation"
    fig.add_trace(go.Scatter(
        x=[q.vgs_q], y=[q.id_q * 1000.0],
        mode="markers",
        name="Q-point",
        marker=dict(
            symbol="circle" if valid else "circle-open",
            size=12,
            color="#2ca02c" if valid else "#d62728",
            line=dict(width=2, color="#2ca02c" if valid else "#d62728"),
        ),
    ))

    if valid:
        fig.add_shape(type="line", x0=q.vgs_q, x1=q.vgs_q, y0=0.0,
                      y1=q.id_q * 1000.0, line=dict(dash="dot", width=1,
                                                    color="#888888"))
        fig.add_shape(type="line", x0=v_p, x1=q.vgs_q, y0=q.id_q * 1000.0,
                      y1=q.id_q * 1000.0, line=dict(dash="dot", width=1,
                                                    color="#888888"))
        label = f"Q ({q.vgs_q:.2f} V, {q.id_q * 1000:.2f} mA)"
    else:
        label = "not valid"

    fig.add_annotation(
        x=q.vgs_q, y=q.id_q * 1000.0, text=label,
        showarrow=True, arrowhead=2, ax=-40, ay=40,
        font=dict(color="#2ca02c" if valid else "#d62728"),
    )

    fig.update_xaxes(title_text="V_GS (V)", range=[v_p, 0.0], zeroline=False)
    fig.update_yaxes(title_text="I_D (mA)", range=[0.0, 1.1 * id_ss_ma])
    fig.update_layout(title="Transfer characteristic", showlegend=True,
                      margin=dict(l=10, r=10, t=50, b=10))
    return fig

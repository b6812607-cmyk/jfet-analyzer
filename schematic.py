"""Self-bias circuit schematic: V_DD, R_D, the JFET, R_S, and R_G."""

import matplotlib

matplotlib.use("Agg")  # render PNGs headless; no GUI backend needed

import schemdraw
import schemdraw.elements as elm

from jfet import QPoint


def _jfet(d: schemdraw.Drawing, x: float, y_top: float, height: float = 2.2) -> None:
    """N-channel JFET: drain at (x, y_top), source below, gate lead to the left."""
    y_bot = y_top - height
    y_mid = (y_top + y_bot) / 2

    d += elm.Line().at((x, y_top)).to((x, y_top - 0.6))
    d += elm.Line().at((x, y_top - 0.6)).to((x, y_bot + 0.6)).linewidth(5)
    d += elm.Line().at((x, y_bot + 0.6)).to((x, y_bot))

    # Gate electrode, parallel to the channel, with its lead and the
    # N-channel arrow pointing into the channel.
    d += elm.Line().at((x - 0.45, y_mid + 0.55)).to((x - 0.45, y_mid - 0.55)).linewidth(5)
    d += elm.Line().at((x - 1.6, y_mid)).to((x - 0.6, y_mid))
    d += elm.Arrow().at((x - 0.6, y_mid)).to((x - 0.5, y_mid))


def draw_circuit(v_dd: float, r_d: float, r_s: float,
                 q: QPoint | None = None) -> schemdraw.Drawing:
    """Draw the self-bias circuit.

    Inputs are SI. ``q`` adds the computed point beside the circuit; callers
    pass ``None`` unless the operating point is valid, because in the ohmic
    region those currents are not what the real circuit carries.
    """
    d = schemdraw.Drawing(margin=0.28)

    rail_y = 9.0
    jfet_top = 6.5
    jfet_h = 2.2
    gate_y = jfet_top - jfet_h / 2
    ground_y = 1.8

    d += elm.Dot().at((0, rail_y))
    d += elm.Label().at((-0.25, rail_y + 0.35)).label(
        f"V_DD = {v_dd:g} V", loc="right")

    d += elm.Resistor().at((0, rail_y)).down().to((0, jfet_top))
    d += elm.Label().at((-0.8, (rail_y + jfet_top) / 2)).label(
        f"R_D\n{r_d / 1000:.1f} kΩ", loc="left", fontsize=9)

    _jfet(d, 0.0, jfet_top, jfet_h)
    d += elm.Label().at((1.1, gate_y + 0.55)).label("Q1", loc="right")

    d += elm.Resistor().at((0, jfet_top - jfet_h)).down().to((0, ground_y))
    d += elm.Label().at((-0.8, (jfet_top - jfet_h + ground_y) / 2)).label(
        f"R_S\n{r_s / 1000:.1f} kΩ", loc="left", fontsize=9)
    d += elm.Ground().at((0, ground_y))

    gate_x = -2.0
    d += elm.Line().at((-1.6, gate_y)).to((gate_x, gate_y))
    d += elm.Resistor().at((gate_x, gate_y)).down().to((gate_x, ground_y))
    d += elm.Line().at((gate_x, ground_y)).to((0, ground_y))
    d += elm.Dot().at((0, ground_y))

    d += elm.Label().at((gate_x - 0.65, gate_y - 0.6)).label("R_G", loc="left")
    d += elm.Label().at((gate_x - 0.65, gate_y - 1.1)).label(
        "I_G = 0 => V_G = 0 V", loc="left", fontsize=8)

    if q is not None:
        d += elm.Label().at((-4.6, rail_y + 0.2)).label(
            f"I_DQ = {q.id_q * 1000:.2f} mA\n"
            f"V_GSQ = {q.vgs_q:.2f} V\n"
            f"V_DSQ = {q.vds_q:.2f} V",
            loc="left", fontsize=9,
        )

    return d

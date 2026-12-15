"""DC analysis of an N-channel JFET in the self-bias configuration.

Public units are SI: amperes, volts, ohms. The UI converts mA and kOhm
at its own edge.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class QPoint:
    id_q: float          # A
    vgs_q: float         # V
    vds_q: float         # V
    sat_boundary: float  # V, equals vgs_q - v_p
    region: str          # "saturation" | "ohmic" | "invalid"


def solve_bias(i_dss: float, v_p: float, r_s: float, v_dd: float, r_d: float) -> QPoint:
    """Return the self-bias operating point.

    Shockley in saturation is  I_D = I_DSS (1 - V_GS/V_P)^2  and the bias
    line is V_GS = -I_D R_S. Substituting gives a quadratic in I_D with two
    real roots; the larger root sits below V_P and is unphysical. Writing
    k = R_S/|V_P| and rationalising the smaller root removes both the
    spurious root and the R_S = 0 division:

        I_DQ = 2 I_DSS / (2 I_DSS k + 1 + sqrt(4 I_DSS k + 1))

    At k = 0 this is I_DSS, so a shorted R_S needs no special case.

    Raises ValueError on inputs the model cannot describe.
    """
    if i_dss <= 0:
        raise ValueError("I_DSS must be greater than zero")
    if v_p >= 0:
        raise ValueError("V_P must be negative for an N-channel JFET (e.g. -4 V)")
    if r_s < 0:
        raise ValueError("R_S must not be negative")
    if r_d < 0:
        raise ValueError("R_D must not be negative")
    if v_dd <= 0:
        raise ValueError("V_DD must be greater than zero")

    k = r_s / abs(v_p)
    id_q = 2 * i_dss / (2 * i_dss * k + 1 + math.sqrt(4 * i_dss * k + 1))

    # The + 0.0 turns a -0.0 into 0.0, so a shorted R_S never prints "-0.00 V".
    vgs_q = -id_q * r_s + 0.0
    vds_q = v_dd - id_q * (r_d + r_s)
    sat_boundary = vgs_q - v_p

    if vds_q < 0:
        region = "invalid"
    elif vds_q >= sat_boundary:
        region = "saturation"
    else:
        region = "ohmic"

    return QPoint(id_q=id_q, vgs_q=vgs_q, vds_q=vds_q,
                  sat_boundary=sat_boundary, region=region)

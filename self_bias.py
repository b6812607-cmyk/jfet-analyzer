"""N-channel JFET self-bias analysis (Shockley saturation model).

Units (consistent throughout): V for voltages, mA for currents,
kOhm for resistors. mA * kOhm = V, so VGS = -ID*RS needs no conversion.

Gate is grounded and IG is approximately zero, so VG = 0 and
VGS = -ID*RS. Substituting into Shockley's equation
ID = IDSS*(1 - VGS/VP)^2 gives a quadratic in ID; only the smaller root
satisfies the physical range VP <= VGS <= 0.
"""

import math
import sys
from dataclasses import dataclass

from transfer import validate_params


@dataclass(frozen=True)
class BiasResult:
    id_q_ma: float    # drain current at Q-point (mA)
    vgs_q_v: float    # gate-source voltage at Q-point (V)
    vds_q_v: float    # drain-source voltage at Q-point (V)
    sat_min_v: float  # VGSQ - VP (V); saturation needs VDSQ >= this
    region: str       # "saturation" | "ohmic" | "invalid"


def solve_self_bias(v_dd: float, r_d_kohm: float, r_s_kohm: float,
                    i_dss_ma: float, v_p: float) -> BiasResult:
    """Inputs: VDD (V), RD (kOhm), RS (kOhm), IDSS (mA), VP (V, negative).

    Output: BiasResult with IDQ (mA), VGSQ (V), VDSQ (V), VGSQ - VP (V)
    and a region verdict. Raises ValueError on non-physical inputs.

    With k = RS/|VP| (1/mA), the physical root of the quadratic is
        IDQ = 2*IDSS / (2*IDSS*k + 1 + sqrt(4*IDSS*k + 1))
    which also handles RS = 0 (IDQ = IDSS, VGSQ = 0) without a special case.
    """
    validate_params(i_dss_ma, v_p)
    if not math.isfinite(v_dd) or v_dd <= 0:
        raise ValueError("VDD must be a finite number greater than 0 V")
    if not math.isfinite(r_d_kohm) or r_d_kohm < 0:
        raise ValueError("RD must be a finite number >= 0 kOhm")
    if not math.isfinite(r_s_kohm) or r_s_kohm < 0:
        raise ValueError("RS must be a finite number >= 0 kOhm")

    k = r_s_kohm / abs(v_p)
    id_q = 2.0 * i_dss_ma / (
        2.0 * i_dss_ma * k + 1.0 + math.sqrt(4.0 * i_dss_ma * k + 1.0)
    )
    vgs_q = -id_q * r_s_kohm + 0.0  # + 0.0 avoids printing "-0.00 V"
    vds_q = v_dd - id_q * (r_d_kohm + r_s_kohm)
    sat_min = vgs_q - v_p

    if vds_q < 0:
        region = "invalid"
    elif vds_q >= sat_min:
        region = "saturation"
    else:
        region = "ohmic"

    return BiasResult(id_q_ma=id_q, vgs_q_v=vgs_q, vds_q_v=vds_q,
                      sat_min_v=sat_min, region=region)


def format_report(result: BiasResult) -> str:
    """Input: BiasResult. Output: multi-line text with values and verdict.

    Only a saturated Q-point prints a success line; ohmic and negative-VDS
    cases print WARNING and explain why the saturation model does not apply.
    """
    lines = [
        f"IDQ  = {result.id_q_ma:.2f} mA",
        f"VGSQ = {result.vgs_q_v:.2f} V",
        f"VDSQ = {result.vds_q_v:.2f} V",
    ]
    if result.region == "saturation":
        lines.append(
            f"SATURATION: VDSQ = {result.vds_q_v:.2f} V >= "
            f"VGSQ - VP = {result.sat_min_v:.2f} V -> Shockley model valid"
        )
    elif result.region == "ohmic":
        lines.append(
            f"WARNING: ohmic region: VDSQ = {result.vds_q_v:.2f} V < "
            f"VGSQ - VP = {result.sat_min_v:.2f} V -> saturation model "
            "does not apply; this Q-point is not valid"
        )
    else:
        lines.append(
            f"WARNING: VDSQ = {result.vds_q_v:.2f} V is negative; "
            "no valid operating point with these resistors"
        )
    return "\n".join(lines)


def main(argv=None) -> BiasResult:
    """Inputs: optional list of 5 strings [VDD RD RS IDSS VP]; defaults if none.

    Output: BiasResult (also printed to stdout). Input errors exit with a
    plain message instead of a traceback.
    """
    args = sys.argv[1:] if argv is None else argv
    if args:
        if len(args) != 5:
            raise SystemExit("usage: python self_bias.py [VDD RD RS IDSS VP]")
        try:
            v_dd, r_d, r_s, i_dss, v_p = (float(a) for a in args)
        except ValueError:
            raise SystemExit("all five arguments must be numbers")
    else:
        v_dd, r_d, r_s, i_dss, v_p = 20.0, 2.2, 1.0, 12.0, -4.0

    try:
        result = solve_self_bias(v_dd, r_d, r_s, i_dss, v_p)
    except ValueError as exc:
        raise SystemExit(f"Input error: {exc}")

    print("N-channel JFET self-bias analysis (gate grounded, IG = 0 => VGS = -ID*RS)")
    print(f"VDD={v_dd:g} V  RD={r_d:g} kOhm  RS={r_s:g} kOhm  "
          f"IDSS={i_dss:g} mA  VP={v_p:g} V")
    print(format_report(result))
    return result


if __name__ == "__main__":
    main()

"""Display strings for one Q-point, in the app's fixed units (V, mA)."""

from jfet import QPoint


def format_results(q: QPoint) -> tuple[str, str]:
    """Return (numbers_line, verdict_line) for one operating point."""
    numbers = (
        f"V_GSQ = {q.vgs_q:.2f} V · I_DQ = {q.id_q * 1000:.2f} mA "
        f"· V_DSQ = {q.vds_q:.2f} V"
    )
    if q.region == "saturation":
        verdict = (
            f"✓ saturation: V_DSQ = {q.vds_q:.2f} V ≥ "
            f"V_GSQ - V_P = {q.sat_boundary:.2f} V"
        )
    elif q.region == "ohmic":
        verdict = (
            f"⚠ ohmic region: V_DSQ = {q.vds_q:.2f} V < "
            f"V_GSQ - V_P = {q.sat_boundary:.2f} V "
            "— the Shockley model does not apply; this Q-point is not valid."
        )
    else:
        verdict = (
            f"⚠ V_DSQ = {q.vds_q:.2f} V is negative; "
            "no valid operating point with these resistors."
        )
    return numbers, verdict

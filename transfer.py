"""N-channel JFET transfer characteristic (Shockley model) with a simple plot.

Units: V for voltages, mA for currents. I_D (mA) vs V_GS (V).
"""

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # save PNG without needing a display
import matplotlib.pyplot as plt

I_DSS_MA = 8.0
V_P = -4.0
N_POINTS = 201
PLOT_PATH = "outputs/transfer_curve.png"


def validate_params(i_dss_ma: float, v_p: float) -> None:
    """Inputs: I_DSS in mA, V_P in V. Output: None.

    Raises ValueError unless both are finite, I_DSS > 0 and V_P < 0
    (N-channel JFET).
    """
    if not math.isfinite(i_dss_ma) or i_dss_ma <= 0:
        raise ValueError("I_DSS must be a finite number greater than 0 mA")
    if not math.isfinite(v_p) or v_p >= 0:
        raise ValueError("V_P must be negative for an N-channel JFET (e.g. -4 V)")


def id_transfer(vgs: float, i_dss_ma: float, v_p: float) -> float:
    """Inputs: V_GS in V, I_DSS in mA, V_P in V (negative). Output: I_D in mA.

    V_GS <= V_P is cutoff (I_D = 0). For V_P < V_GS <= 0:
        I_D = I_DSS * (1 - V_GS / V_P)^2
    Invalid parameters or V_GS > 0 raise ValueError.
    """
    validate_params(i_dss_ma, v_p)
    if not math.isfinite(vgs):
        raise ValueError("V_GS must be a finite number in volts")
    if vgs <= v_p:
        return 0.0
    if vgs > 0:
        raise ValueError("V_GS must be <= 0 V (valid range V_P <= V_GS <= 0)")
    return i_dss_ma * (1.0 - vgs / v_p) ** 2


def transfer_data(i_dss_ma: float, v_p: float, n: int = N_POINTS):
    """Inputs: I_DSS in mA, V_P in V, number of points n. Output: (vgs, ids).

    vgs is a list of n evenly spaced values from V_P to 0 V; ids is the
    matching list of I_D values in mA.
    """
    validate_params(i_dss_ma, v_p)
    if n < 2:
        raise ValueError("n must be at least 2")
    vgs_values = [v_p + (0.0 - v_p) * i / (n - 1) for i in range(n)]
    id_values = [id_transfer(v, i_dss_ma, v_p) for v in vgs_values]
    return vgs_values, id_values


def plot_transfer(i_dss_ma: float, v_p: float,
                  out_path: str | Path | None = None, n: int = N_POINTS):
    """Inputs: I_DSS in mA, V_P in V, output PNG path (default PLOT_PATH),
    number of points.

    Output: the matplotlib Figure (also saves the PNG). The axes are
    labelled V_GS (V) and I_D (mA).
    """
    if out_path is None:
        out_path = PLOT_PATH
    vgs_values, id_values = transfer_data(i_dss_ma, v_p, n)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(vgs_values, id_values, color="#1f77b4", linewidth=2,
            label="Shockley curve")
    ax.set_title("N-channel JFET transfer characteristic")
    ax.set_xlabel("V_GS (V)")
    ax.set_ylabel("I_D (mA)")
    ax.set_xlim(v_p, 0)
    ax.set_ylim(0, 1.1 * i_dss_ma)
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    fig.tight_layout()
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(str(out_path), dpi=150)
    return fig


def main(argv=None) -> None:
    """Inputs: optional list of 2 strings [IDSS(mA) VP(V)]; defaults 8 mA, -4 V.

    Output: None; prints the data summary, saves the plot PNG.
    Input errors exit with a plain message instead of a traceback.
    """
    args = sys.argv[1:] if argv is None else argv
    if args:
        if len(args) != 2:
            raise SystemExit("usage: python transfer.py [IDSS(mA) VP(V)]")
        try:
            i_dss, v_p = (float(a) for a in args)
        except ValueError:
            raise SystemExit("IDSS and VP must be numbers")
    else:
        i_dss, v_p = I_DSS_MA, V_P

    try:
        vgs_values, id_values = transfer_data(i_dss, v_p)
        fig = plot_transfer(i_dss, v_p)
    except ValueError as exc:
        raise SystemExit(f"Input error: {exc}")
    plt.close(fig)

    mid = v_p / 2.0
    print(f"Transfer characteristic: {len(vgs_values)} points, "
          f"V_GS from {vgs_values[0]:.1f} V to {vgs_values[-1]:.1f} V")
    print(f"I_D at V_GS = V_P = {v_p:.1f} V (cutoff): {id_values[0]:.2f} mA")
    print(f"I_D at V_GS = {mid:.1f} V: {id_transfer(mid, i_dss, v_p):.2f} mA")
    print(f"I_D at V_GS = 0 V (I_DSS): {id_values[-1]:.2f} mA")
    print(f"Saved plot: {PLOT_PATH}")


if __name__ == "__main__":
    main()

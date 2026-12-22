import math

import matplotlib.pyplot as plt
import pytest

from transfer import id_transfer, plot_transfer, transfer_data


def test_zero_vgs_gives_idss():
    assert id_transfer(0.0, 12.0, -4.0) == pytest.approx(12.0)


def test_midpoint_follows_square_law():
    # I_D = 12 * (1 - (-2)/(-4))^2 = 12 * 0.25 = 3 mA
    assert id_transfer(-2.0, 12.0, -4.0) == pytest.approx(3.0)


@pytest.mark.parametrize("vgs", [-4.0, -5.0, -10.0])
def test_at_or_below_pinch_off_is_cutoff(vgs):
    assert id_transfer(vgs, 12.0, -4.0) == 0.0


def test_vgs_above_zero_is_rejected():
    with pytest.raises(ValueError, match="V_GS"):
        id_transfer(0.5, 12.0, -4.0)


@pytest.mark.parametrize("i_dss", [0.0, -1.0, math.nan, math.inf])
def test_invalid_idss_rejected(i_dss):
    with pytest.raises(ValueError, match="I_DSS"):
        id_transfer(-1.0, i_dss, -4.0)


@pytest.mark.parametrize("v_p", [0.0, 4.0, math.nan, math.inf])
def test_invalid_vp_rejected(v_p):
    with pytest.raises(ValueError, match="V_P"):
        id_transfer(-1.0, 12.0, v_p)


def test_curve_spans_vp_to_zero_with_square_law():
    vgs, ids = transfer_data(12.0, -4.0, n=5)
    assert vgs == pytest.approx([-4.0, -3.0, -2.0, -1.0, 0.0])
    # 12*(1-3/4)^2=0.75, 12*(1-1/2)^2=3.0, 12*(1-1/4)^2=6.75
    assert ids == pytest.approx([0.0, 0.75, 3.0, 6.75, 12.0])


def test_plot_labels_units_and_saves_file(tmp_path):
    out = tmp_path / "transfer.png"
    fig = plot_transfer(12.0, -4.0, out_path=out)
    ax = fig.axes[0]
    assert ax.get_xlabel() == "V_GS (V)"
    assert ax.get_ylabel() == "I_D (mA)"
    assert out.stat().st_size > 5000
    assert len(ax.lines[0].get_xdata()) == 201
    plt.close(fig)


def test_cli_defaults_to_8ma_vp_minus_4(tmp_path, monkeypatch, capsys):
    import transfer
    monkeypatch.setattr(transfer, "PLOT_PATH", str(tmp_path / "out.png"))
    transfer.main([])
    out = capsys.readouterr().out
    assert "V_GS from -4.0 V to 0.0 V" in out
    assert "I_D at V_GS = -2.0 V: 2.00 mA" in out
    assert "I_D at V_GS = 0 V (I_DSS): 8.00 mA" in out
    assert (tmp_path / "out.png").exists()


def test_cli_accepts_idss_and_vp_arguments(tmp_path, monkeypatch, capsys):
    import transfer
    monkeypatch.setattr(transfer, "PLOT_PATH", str(tmp_path / "out.png"))
    transfer.main(["10", "-4"])
    out = capsys.readouterr().out
    assert "I_D at V_GS = -2.0 V: 2.50 mA" in out
    assert "I_D at V_GS = 0 V (I_DSS): 10.00 mA" in out


def test_cli_rejects_positive_vp(capsys):
    import transfer
    with pytest.raises(SystemExit) as exc:
        transfer.main(["8", "4"])
    assert "V_P must be negative" in str(exc.value)

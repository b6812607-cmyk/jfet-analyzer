"""Lab 06 core engine: N-channel FET DC bias and Q-point analysis.

Devices: jfet (Shockley, VP <= VGS <= 0), dmosfet (Shockley, VGS >= VP,
positive VGS allowed), emosfet (ID = K*(VGS-VT)^2 when VGS > VT).
Units: V, mA, kOhm, K in mA/V^2 (mA*kOhm = V). Node voltages use ground ref.
Every analyze() call recomputes only from its payload (no cached results).
"""
from __future__ import annotations

import math
from typing import Any, Dict, List

EPS = 1e-9
TOL = 1e-7

DEVICE_LABELS = {"jfet": "JFET (N-channel)", "dmosfet": "d-MOSFET (N-channel)",
                 "emosfet": "e-MOSFET (N-channel)"}
BIAS_LABELS = {"fixed": "Fixed Bias", "self": "Self-Bias",
               "divider": "Voltage-Divider Bias",
               "feedback": "Feedback Bias (Drain-to-Gate)"}
ALLOWED_PAIRS = {
    ("jfet", "fixed"): "EE01", ("jfet", "self"): "EE02",
    ("jfet", "divider"): "EE03", ("dmosfet", "fixed"): "EE04",
    ("dmosfet", "self"): "EE05", ("dmosfet", "divider"): "EE06",
    ("emosfet", "fixed"): "EE07", ("emosfet", "divider"): "EE08",
    ("emosfet", "feedback"): "EE09",
}
CASE_TITLES = {
    "EE01": "JFET — Fixed Bias", "EE02": "JFET — Self-Bias",
    "EE03": "JFET — Voltage-Divider Bias", "EE04": "d-MOSFET — Fixed Bias",
    "EE05": "d-MOSFET — Self-Bias", "EE06": "d-MOSFET — Voltage-Divider Bias",
    "EE07": "e-MOSFET — Fixed Bias", "EE08": "e-MOSFET — Voltage-Divider Bias",
    "EE09": "e-MOSFET — Feedback Bias",
}

# RG is 1000 kOhm (1 MOhm) wherever used; ideal DC analysis has IG = 0 so RG
# never changes the Q-point. Fixed/feedback topologies are source-grounded.
def _p(case, device, bias, **v):
    base = dict(vdd=15.0, rd=2.0, rs=0.0, rg=1000.0, vg=0.0,
                r1=400.0, r2=100.0, idss=8.0, vp=-4.0, vt=2.0, k=1.0)
    base.update(v)
    real = {"TEST_EE02_LOW_VDD": "EE02", "TEST_EE07_CUTOFF": "EE07",
            "TEST_EE01_JFET_POS_VGS": "EE01"}.get(case, case)
    return dict(id=case, case_id=real, device=device, bias=bias, values=base)

PRESETS = [
    _p("EE01", "jfet", "fixed", vg=-1.0),
    _p("EE02", "jfet", "self", rd=2.0, rs=1.0),
    _p("EE03", "jfet", "divider", rd=1.0, rs=1.0, r1=400.0, r2=100.0),
    _p("EE04", "dmosfet", "fixed", rd=0.5, vg=1.0),
    _p("EE05", "dmosfet", "self", rd=2.0, rs=1.0),
    _p("EE06", "dmosfet", "divider", rd=0.5, rs=0.2, r1=400.0, r2=100.0),
    _p("EE07", "emosfet", "fixed", rd=2.0, vt=2.0, k=1.0, vg=4.0),
    _p("EE08", "emosfet", "divider", rd=2.0, rs=0.5, vt=2.0, k=0.5,
       r1=200.0, r2=100.0),
    _p("EE09", "emosfet", "feedback", vdd=12.0, rd=2.0, vt=2.0, k=1.0),
    _p("TEST_EE02_LOW_VDD", "jfet", "self", vdd=6.0, rd=2.0, rs=1.0),
    _p("TEST_EE07_CUTOFF", "emosfet", "fixed", rd=2.0, vt=2.0, k=1.0,
       vg=1.5),
    _p("TEST_EE01_JFET_POS_VGS", "jfet", "fixed", rd=0.5, vg=1.0),
]


class InputError(ValueError):
    """Invalid input or unsupported device/bias combination."""

    def __init__(self, messages):
        self.messages = messages if isinstance(messages, list) else [messages]
        super().__init__("; ".join(self.messages))


def _num(payload: Dict[str, Any], key: str, label: str, errors: List[str]):
    raw = payload.get(key)
    if raw is None or raw == "":
        errors.append(f"{label} ({key}) ต้องระบุตัวเลข")
        return None
    if isinstance(raw, bool):
        errors.append(f"{label} ({key}) ต้องเป็นตัวเลข")
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError):
        errors.append(f"{label} ({key}) ต้องเป็นตัวเลข")
        return None
    if not math.isfinite(val):
        errors.append(f"{label} ({key}) ต้องเป็นค่าจำกัด (finite)")
        return None
    return val


def parse_inputs(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate and normalise the JSON payload; raise InputError on failure."""
    if not isinstance(payload, dict):
        raise InputError("payload ต้องเป็น JSON object")
    device = str(payload.get("device", "")).strip().lower()
    bias = str(payload.get("bias", "")).strip().lower()
    aliases = {"d-mosfet": "dmosfet", "e-mosfet": "emosfet"}
    device = aliases.get(device, device)
    if (device, bias) not in ALLOWED_PAIRS:
        raise InputError(f"ไม่รองรับ Device/Bias คู่นี้: {device!r} / {bias!r} "
                         "(มี EE01–EE09 ตามใบงานเท่านั้น)")
    e: List[str] = []
    vdd = _num(payload, "vdd", "VDD", e)
    rd = _num(payload, "rd", "RD", e)
    rs = _num(payload, "rs", "RS", e) if bias in ("self", "divider") else 0.0
    rg = _num(payload, "rg", "RG", e) if bias in ("fixed", "self", "feedback") else 0.0
    vg = _num(payload, "vg", "Gate Bias VG", e) if bias == "fixed" else 0.0
    r1 = _num(payload, "r1", "R1", e) if bias == "divider" else 0.0
    r2 = _num(payload, "r2", "R2", e) if bias == "divider" else 0.0
    if e:
        raise InputError(e)
    if vdd <= 0:
        e.append("VDD ต้องมากกว่า 0 V")
    if rd < 0:
        e.append("RD ต้อง >= 0 kΩ")
    if bias in ("self", "divider") and rs < 0:
        e.append("RS ต้อง >= 0 kΩ")
    if bias in ("fixed", "self", "feedback") and rg < 0:
        e.append("RG ต้อง >= 0 kΩ")
    if bias == "fixed":
        raw_rs = payload.get("rs", 0)
        try:
            if raw_rs not in (None, "") and abs(float(raw_rs)) > EPS:
                e.append("Fixed Bias topology ต้องใช้ RS = 0 kΩ (Source grounded)")
        except (TypeError, ValueError):
            e.append("RS ต้องเป็นตัวเลข")
    if bias == "feedback":
        raw_rs = payload.get("rs", 0)
        try:
            if raw_rs not in (None, "") and abs(float(raw_rs)) > EPS:
                e.append("Feedback Bias topology ต้องใช้ RS = 0 kΩ (Source grounded)")
        except (TypeError, ValueError):
            e.append("RS ต้องเป็นตัวเลข")
    if bias == "divider":
        if r1 <= 0 or r2 <= 0:
            e.append("R1 และ R2 ต้องมากกว่า 0 kΩ (voltage divider)")
    out = {"device": device, "bias": bias, "vdd": vdd, "rd": rd, "rs": rs}
    if bias in ("fixed", "self", "feedback"):
        out["rg"] = rg
    if bias == "fixed":
        out["vg"] = vg
    if bias == "divider":
        out["r1"], out["r2"] = r1, r2
    if device in ("jfet", "dmosfet"):
        idss = _num(payload, "idss", "IDSS", e)
        vp = _num(payload, "vp", "VP", e)
        if idss is not None and idss <= 0:
            e.append("IDSS ต้องมากกว่า 0 mA")
        if vp is not None and vp >= 0:
            e.append("VP ต้องน้อยกว่า 0 V สำหรับ N-channel JFET/d-MOSFET")
        out["idss"], out["vp"] = idss, vp
    else:
        vt = _num(payload, "vt", "VT", e)
        k = _num(payload, "k", "K", e)
        if vt is not None and vt <= 0:
            e.append("VT ต้องมากกว่า 0 V สำหรับ e-MOSFET enhancement")
        if k is not None and k <= 0:
            e.append("K ต้องมากกว่า 0 mA/V²")
        out["vt"], out["k"] = vt, k
    if e:
        raise InputError(e)
    return out


def transfer(vgs: float, dev: str, inp: Dict[str, Any]) -> float:
    """Saturation transfer current I_D (mA) at V_GS (V), piecewise by region."""
    if dev in ("jfet", "dmosfet"):
        vp = inp["vp"]
        if vgs <= vp:
            return 0.0
        return inp["idss"] * (1.0 - vgs / vp) ** 2
    vt = inp["vt"]
    if vgs <= vt:
        return 0.0
    return inp["k"] * (vgs - vt) ** 2


def _fmt(x: float, d: int = 4) -> str:
    return f"{x:.{d}f}"


def analyze(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Run a fresh DC analysis for one payload and return JSON-safe results."""
    inp = parse_inputs(payload)
    dev, bias = inp["device"], inp["bias"]
    case_id = ALLOWED_PAIRS[(dev, bias)]
    vdd, rd = inp["vdd"], inp["rd"]
    if bias == "divider":
        rs = inp["rs"]
        vg_div = vdd * inp["r2"] / (inp["r1"] + inp["r2"])
        a, b = vg_div, rs
        vg_text = (f"V_G = V_DD·R2/(R1+R2) = {_fmt(vdd)}·{_fmt(inp['r2'])}/"
                   f"({_fmt(inp['r1'])}+{_fmt(inp['r2'])}) = {_fmt(vg_div)} V")
    elif bias == "self":
        rs = inp["rs"]
        vg_div = 0.0
        a, b = 0.0, rs
        vg_text = "V_G = 0 V (Gate ต่อ ground ผ่าน R_G, I_G ≈ 0)"
    elif bias == "fixed":
        rs = 0.0
        vg_div = inp["vg"]
        a, b = inp["vg"], 0.0
        vg_text = f"V_G = V_G(input) = {_fmt(inp['vg'])} V (I_G ≈ 0 → ไม่มีแรงดันตกคร่อม R_G)"
    else:  # feedback: VGS = VDS = VDD - ID*RD (RS = 0)
        rs = 0.0
        vg_div = None
        a, b = vdd, rd
        vg_text = (f"V_G = V_D (ผ่าน R_G, I_G ≈ 0); V_GS = V_DD − I_D·R_D "
                   f"= {_fmt(vdd)} − I_D·{_fmt(rd)}")
    if dev in ("jfet", "dmosfet"):
        th_name, threshold = "V_P", inp["vp"]
        th_label = "V_P"
        model_eq = (f"Shockley: I_D = I_DSS(1 − V_GS/V_P)², "
                    f"I_DSS = {_fmt(inp['idss'])} mA, V_P = {_fmt(inp['vp'])} V; "
                    "V_GS ≤ V_P → Cutoff (I_D = 0)")
    else:
        th_name, threshold = "V_T", inp["vt"]
        th_label = "V_T"
        model_eq = (f"Square-law: I_D = K(V_GS − V_T)² เมื่อ V_GS > V_T; I_D = 0 "
                    f"เมื่อ V_GS ≤ V_T; K = {_fmt(inp['k'])} mA/V², V_T = {_fmt(inp['vt'])} V")
    active = a > threshold + EPS
    if active:
        if b <= EPS:
            vgs_q = a
            id_q = transfer(vgs_q, dev, inp)
            method = "direct"
        else:
            lo, hi = threshold, a
            for _ in range(120):
                mid = 0.5 * (lo + hi)
                if transfer(mid, dev, inp) - (a - mid) / b > 0:
                    hi = mid
                else:
                    lo = mid
            vgs_q = 0.5 * (lo + hi)
            id_q = transfer(vgs_q, dev, inp)
            method = "bisection"
    else:
        vgs_q, id_q, method = a, 0.0, "cutoff"
    vs = id_q * rs
    vd = vdd - id_q * rd
    vg_node = vgs_q + vs
    vds = vd - vs
    sat_min = vgs_q - threshold
    warnings: List[Dict[str, str]] = []
    notes: List[str] = []
    if not active:
        status, region = "CUTOFF", "Cutoff"
        model_valid = op_valid = False
        checks_sat = None
    else:
        codes = []
        if dev == "jfet" and vgs_q > EPS:
            codes.append("JFET_VGS_POSITIVE")
            warnings.append({
                "code": "JFET_VGS_POSITIVE",
                "title": "JFET V_GS > 0 — นอกขอบเขตแบบจำลอง",
                "message": (f"V_GSQ = {_fmt(vgs_q)} V > 0 V: JFET N-channel "
                            "gate-channel junction ถูก forward bias; Shockley "
                            "model ต้องมี V_P ≤ V_GS ≤ 0 จึงใช้ผลนี้เป็น Q-point "
                            "ที่ถูกต้องไม่ได้")})
        if vds < -EPS:
            codes.append("NEGATIVE_VDS")
            warnings.append({
                "code": "NEGATIVE_VDS",
                "title": "V_DS < 0 — ไม่มี operating point ในวงจร",
                "message": (f"V_DSQ = {_fmt(vds)} V < 0 V: ตัวต้านทานรวม "
                            "(RD+RS) หรือ VDD ทำให้ไม่สามารถมี Q-point ใน "
                            "Saturation ได้")})
        elif vds < sat_min - TOL:
            codes.append("NON_SATURATION")
            warnings.append({
                "code": "NON_SATURATION",
                "title": "ไม่อยู่ใน Saturation — Saturation model ใช้ไม่ได้",
                "message": (f"V_DSQ = {_fmt(vds)} V < V_GSQ − {th_label} = "
                            f"{_fmt(sat_min)} V: อุปกรณ์อยู่ใน Ohmic/Triode "
                            "region; สมการ Saturation model ใช้ไม่ได้ และ "
                            "Q-point นี้ไม่ถือว่าถูกต้อง")})
        if warnings:
            status, model_valid, op_valid = "WARNING", False, False
            parts = []
            if "JFET_VGS_POSITIVE" in codes:
                parts.append("V_GS > 0 (นอกโมเดล JFET)")
            if "NEGATIVE_VDS" in codes:
                parts.append("V_DS < 0")
            if "NON_SATURATION" in codes:
                parts.append("Ohmic/Triode (ไม่ใช่ Saturation)")
            region = " + ".join(parts) or "Invalid"
        else:
            status, region = "MODEL_VALID", "Saturation"
            model_valid = op_valid = True
            if dev == "dmosfet" and vgs_q > EPS:
                notes.append(
                    f"V_GSQ = +{_fmt(vgs_q)} V > 0: d-MOSFET ทำงานใน enhancement "
                    "mode ได้เพราะ gate ถูก isolate ด้วย oxide; ยอมรับได้ภายใต้ "
                    "ideal Shockley model (ต่างจาก JFET ที่มี gate junction)")
        checks_sat = (vds + TOL >= sat_min)
    return _finish(inp, dev, bias, case_id, a, b, vg_div, vg_text, th_name,
                   th_label, threshold, model_eq, vgs_q, id_q, vds, vs, vd,
                   vg_node, sat_min, status, region, model_valid, op_valid,
                   warnings, notes, method, checks_sat)


def _finish(inp, dev, bias, case_id, a, b, vg_div, vg_text, th_name, th_label,
            threshold, model_eq, vgs_q, id_q, vds, vs, vd, vg_node, sat_min,
            status, region, model_valid, op_valid, warnings, notes, method,
            checks_sat):
    vdd, rd, rs = inp["vdd"], inp["rd"], inp["rs"]
    active = status != "CUTOFF"
    if bias == "self":
        bias_eq = (f"Self-Bias: V_G = 0, V_S = I_D·R_S, "
                   f"V_GS = −I_D·R_S = −I_D·{_fmt(rs)}")
        bias_short = "V_GS = −I_D·R_S"
    elif bias == "divider":
        bias_eq = (f"Voltage-Divider: V_G = {_fmt(vg_div)} V, "
                   f"V_GS = V_G − I_D·R_S = {_fmt(vg_div)} − I_D·{_fmt(rs)}")
        bias_short = "V_GS = V_G − I_D·R_S"
    elif bias == "fixed":
        bias_eq = (f"Fixed Bias: V_GS = V_G = {_fmt(inp['vg'])} V "
                   "(I_G ≈ 0 → R_G ไม่มีผลต่อ DC)")
        bias_short = "V_GS = V_G"
    else:
        bias_eq = (f"Feedback Bias: V_GS = V_DS = V_DD − I_D·R_D "
                   f"= {_fmt(vdd)} − I_D·{_fmt(rd)} (I_G ≈ 0 → V_G = V_D)")
        bias_short = "V_GS = V_DD − I_D·R_D"
    steps = [model_eq, bias_eq]
    res = abs(id_q - transfer(vgs_q, dev, inp))
    if method == "cutoff":
        steps.append(
            f"ตรวจ Cutoff ที่ I_D = 0: V_GS = {_fmt(a)} V ≤ {th_name} = "
            f"{_fmt(threshold)} V → อุปกรณ์ Cutoff, I_DQ = 0.0000 mA "
            "(ไม่ใช้สมการกำลังสองในโซน Cutoff)")
        root_text = (f"ที่ I_D = 0 ได้ V_GS = {_fmt(a)} V ≤ {th_name} = "
                     f"{_fmt(threshold)} V → Cutoff, ไม่มี active conduction root")
    elif method == "direct":
        steps.append(
            f"{bias_short} กำหนด V_GSQ = {_fmt(vgs_q)} V โดยตรง; แทนในสมการ "
            f"Transfer → I_DQ = {_fmt(id_q)} mA (residual ≈ {res:.2e} mA)")
        root_text = (f"Fixed DC bias กำหนด V_GSQ = {_fmt(vgs_q)} V ชัดเจน; "
                     f"แทนสมการ Transfer ได้ I_DQ = {_fmt(id_q)} mA")
    else:
        steps.append(
            f"แก้สมการร่วมด้วย bisection บนช่วง {th_name} < V_GS < "
            f"{_fmt(a)} V: f(V_GS) = I_D(transfer) − ({_fmt(a)} − V_GS)/"
            f"{_fmt(b)} = 0 → V_GSQ = {_fmt(vgs_q)} V, I_DQ = {_fmt(id_q)} mA "
            f"(residual ≈ {res:.2e} mA)")
        root_text = (
            f"Bisection ถูกจำกัดขอบเขตไว้ที่ {th_label} < V_GS < {_fmt(a)} V: "
            "สมการ Transfer เพิ่มขึ้นเชิงเดี่ยวและ bias line ลดลงเชิงเดี่ยว "
            "จึงมีรากเดียวในช่วงนี้; รากเชิงพีชคณิตอื่น (ถ้ามี) อยู่นอกช่วง "
            f"physical ({th_label} ≤ V_GS) และไม่ถูกเลือก → V_GSQ = "
            f"{_fmt(vgs_q)} V, I_DQ = {_fmt(id_q)} mA")
    steps.append(
        f"Node voltages: V_S = I_DQ·R_S = {_fmt(id_q)}·{_fmt(rs)} = "
        f"{_fmt(vs)} V; V_D = V_DD − I_DQ·R_D = {_fmt(vdd)} − "
        f"{_fmt(id_q)}·{_fmt(rd)} = {_fmt(vd)} V; V_G = V_GSQ + V_S = "
        f"{_fmt(vg_node)} V; V_DSQ = V_D − V_S = {_fmt(vds)} V")
    if active:
        ok_txt = "PASS" if checks_sat else "FAIL"
        steps.append(
            f"Saturation: V_DSQ = {_fmt(vds)} V {'≥' if checks_sat else '<'} "
            f"V_GSQ − {th_label} = {_fmt(sat_min)} V → {ok_txt}")
        if dev == "jfet":
            steps.append(
                "JFET gate constraint: V_P ≤ V_GSQ ≤ 0 → "
                f"{_fmt(inp['vp'])} ≤ {_fmt(vgs_q)} ≤ 0: "
                f"{'PASS' if vgs_q <= EPS else 'FAIL (V_GS > 0, forward-biased gate)'}")
    else:
        steps.append(
            f"Cutoff check: V_GS = {_fmt(vgs_q)} V ≤ {th_name} = "
            f"{_fmt(threshold)} V → PASS; I_DQ = 0 mA")
    steps.append("Physical root: " + root_text)

    checks: List[Dict[str, Any]] = []
    def add(name, expr, ok):
        checks.append({"name": name, "expression": expr, "pass": bool(ok)})
    add("Transfer equation", f"I_DQ − I_D(V_GSQ) = {id_q - transfer(vgs_q, dev, inp):.2e} mA",
        abs(id_q - transfer(vgs_q, dev, inp)) <= TOL)
    if bias == "fixed":
        add("Bias relation", f"V_GSQ = V_G = {_fmt(inp['vg'])} V", abs(vgs_q - inp["vg"]) <= TOL)
    else:
        add("Bias relation", f"V_GSQ = {_fmt(a)} − {_fmt(b)}·I_DQ = "
            f"{_fmt(a - b * id_q)} V", abs(vgs_q - (a - b * id_q)) <= TOL)
    add("Node relation V_GS = V_G − V_S", f"{_fmt(vg_node)} − {_fmt(vs)} = {_fmt(vgs_q)} V",
        abs((vg_node - vs) - vgs_q) <= TOL)
    add("Node relation V_DS = V_D − V_S", f"{_fmt(vd)} − {_fmt(vs)} = {_fmt(vds)} V",
        abs((vd - vs) - vds) <= TOL)
    if active:
        add("Saturation condition", f"V_DSQ = {_fmt(vds)} V ≥ V_GSQ − {th_label} = "
            f"{_fmt(sat_min)} V", checks_sat)
        if dev == "jfet":
            add("JFET gate constraint", f"{_fmt(inp['vp'])} V ≤ V_GSQ = {_fmt(vgs_q)} V ≤ 0 V",
                vgs_q <= EPS)
    else:
        add("Cutoff condition", f"V_GS = {_fmt(vgs_q)} V ≤ {th_name} = {_fmt(threshold)} V", True)
        add("Cutoff current", "I_DQ = 0.0000 mA", abs(id_q) <= EPS)

    model_bounds = {
        "jfet": "V_P ≤ V_GS ≤ 0 (N-channel JFET); V_GS ≤ V_P → Cutoff; V_GS > 0 → นอกขอบเขต",
        "dmosfet": "V_GS ≥ V_P (รวม V_GS บวกได้ภายใต้ ideal model); V_GS ≤ V_P → Cutoff",
        "emosfet": "V_GS > V_T → ใช้งาน; V_GS ≤ V_T → Cutoff",
    }[dev]
    transfer_chart, load_chart = _charts(
        inp, dev, bias, a, b, threshold, th_label, vgs_q, id_q, vds,
        status)
    return {
        "status": status, "case_id": case_id,
        "title": f"{case_id} · {CASE_TITLES[case_id]}",
        "device": dev, "device_label": DEVICE_LABELS[dev],
        "bias": bias, "bias_label": BIAS_LABELS[bias],
        "inputs": {k: inp[k] for k in inp if k not in ("device", "bias")},
        "q": {"id_ma": id_q, "vgs_v": vgs_q, "vds_v": vds,
              "sat_min_v": sat_min, "threshold_v": threshold,
              "threshold_label": th_label},
        "nodes": {"vg_v": vg_node, "vs_v": vs, "vd_v": vd, "vds_v": vds},
        "region": region, "model_valid": model_valid,
        "operating_point_valid": op_valid,
        "warnings": warnings, "notes": notes,
        "checks": checks, "equations": steps,
        "model_equation": model_eq, "bias_equation": bias_eq,
        "model_bounds": model_bounds, "root_note": root_text,
        "root_method": method, "transfer_chart": transfer_chart,
        "load_chart": load_chart, "bias_line": {"a": a, "b": b},
    }


def _charts(inp, dev, bias, a, b, threshold, th_label, vgs_q, id_q, vds_q,
            status):
    active = status != "CUTOFF"
    # ---- Chart 1: transfer characteristic and bias line (VGS axis) ----
    if active:
        if dev == "emosfet":
            lo_base, hi_base = 0.0, max(vgs_q, threshold)
            span = max(hi_base - lo_base, 1.0)
            x_min, x_max = lo_base, hi_base + 0.18 * span
        else:
            lo_base, hi_base = threshold, max(vgs_q, 0.0)
            span = max(hi_base - lo_base, 1.0)
            x_min = lo_base - 0.12 * span
            x_max = hi_base + 0.15 * span
    else:
        if dev == "emosfet":
            lo_base, hi_base = min(0.0, a), max(threshold, a)
            span = max(hi_base - lo_base, 1.0)
            x_min = lo_base - (0.10 * span if lo_base < 0 else 0.0)
            x_max = hi_base + 0.18 * span
        else:
            lo_base, hi_base = min(threshold, a), max(0.0, threshold)
            span = max(hi_base - lo_base, abs(threshold), 1.0)
            x_min = lo_base - 0.10 * span
            x_max = hi_base + 0.10 * span
    n = 241
    xs = [x_min + (x_max - x_min) * i / (n - 1) for i in range(n)]
    ys = [transfer(x, dev, inp) for x in xs]
    y_max = max(max(ys), id_q, 0.5) * 1.12
    if b <= EPS:
        bias_line = [[a, 0.0], [a, y_max]]
    else:
        bias_line = [[a, 0.0], [a - b * y_max, y_max]]
    invalid_region = None
    if dev == "jfet" and x_max > EPS:
        invalid_region = [max(0.0, x_min), x_max]
    transfer_chart = {
        "x_label": "V_GS (V)", "y_label": "I_D (mA)",
        "x_domain": [x_min, x_max], "y_domain": [0.0, y_max],
        "curve": [[round(x, 6), round(y, 6)] for x, y in zip(xs, ys)],
        "bias_line": bias_line, "q_point": [vgs_q, id_q],
        "q_state": "valid" if status == "MODEL_VALID" else
                   ("cutoff" if status == "CUTOFF" else "warning"),
        "threshold_line": {"value": threshold, "label": th_label},
        "invalid_region": invalid_region,
        "curve_label": "Shockley transfer" if dev != "emosfet" else "Square-law transfer",
        "bias_line_label": BIAS_LABELS[bias] + " line",
    }
    # ---- Chart 2: DC drain load line (VDS axis, separate physics) ----
    rtot = inp["rd"] + inp["rs"]
    if rtot > EPS:
        y_int = inp["vdd"] / rtot
        x_min2 = min(0.0, vds_q) * 1.10
        x_max2 = max(inp["vdd"], vds_q, 1.0) * 1.08
        y_at_min = (inp["vdd"] - x_min2) / rtot
        y_max2 = max(y_int, id_q, y_at_min, 0.5) * 1.12
        load_line = [[x_min2, y_at_min],
                     [x_max2, (inp["vdd"] - x_max2) / rtot]]
    else:
        x_min2 = min(0.0, vds_q)
        x_max2 = max(inp["vdd"], vds_q, 1.0) * 1.08
        y_max2 = max(id_q, 0.5) * 1.12
        load_line = [[inp["vdd"], 0.0], [inp["vdd"], y_max2]]
    load_chart = {
        "x_label": "V_DS (V)", "y_label": "I_D (mA)",
        "x_domain": [x_min2, x_max2], "y_domain": [0.0, y_max2],
        "load_line": load_line, "q_point": [vds_q, id_q],
        "q_state": "valid" if status == "MODEL_VALID" else
                   ("cutoff" if status == "CUTOFF" else "warning"),
    }
    return transfer_chart, load_chart


def presets_payload() -> Dict[str, Any]:
    """Static UI metadata only (no computed results); safe to cache."""
    labels = {
        "TEST_EE02_LOW_VDD": "EE02 · VDD=6 V (Warning)",
        "TEST_EE07_CUTOFF": "EE07 · V_G < V_T (Cutoff)",
        "TEST_EE01_JFET_POS_VGS": "EE01 · V_G > 0 (Warning)",
    }
    presets = []
    for p in PRESETS:
        item = dict(p)
        fallback = (p["case_id"] + " · " + CASE_TITLES[p["case_id"]].split(" — ")[0]
                    + " " + BIAS_LABELS[p["bias"]].replace(" Bias", "")
                    .replace("Voltage-Divider", "Divider"))
        item["label"] = labels.get(p["id"]) or fallback
        presets.append(item)
    return {
        "presets": presets, "devices": DEVICE_LABELS, "biases": BIAS_LABELS,
        "allowed_pairs": [{"case_id": v, "device": k[0], "bias": k[1],
                           "title": CASE_TITLES[v]}
                          for k, v in ALLOWED_PAIRS.items()],
    }

import math
import unittest

from fet_analyzer import InputError, PRESETS, analyze, presets_payload


def run(case="EE02", **override):
    p = next((x for x in PRESETS if x["id"] == case), PRESETS[1])
    values = {**p["values"], **override}
    return analyze({"device": p["device"], "bias": p["bias"], **values})


class CoreCases(unittest.TestCase):
    def assertQ(self, r, status, idq, vgs, vds):
        self.assertEqual(r["status"], status, r.get("warnings"))
        q = r["q"]
        self.assertAlmostEqual(q["id_ma"], idq, places=4)
        self.assertAlmostEqual(q["vgs_v"], vgs, places=4)
        self.assertAlmostEqual(q["vds_v"], vds, places=4)

    def test_ee02_jfet_self_bias(self):
        r = run("EE02")
        self.assertQ(r, "MODEL_VALID", 2.0, -2.0, 9.0)
        self.assertEqual(r["nodes"], {"vg_v": 0.0, "vs_v": 2.0, "vd_v": 11.0, "vds_v": 9.0})
        self.assertTrue(r["model_valid"] and r["operating_point_valid"])
        self.assertTrue(all(c["pass"] for c in r["checks"]))

    def test_ee03_jfet_divider(self):
        r = run("EE03")
        self.assertQ(r, "MODEL_VALID", 8 - math.sqrt(15), 3 - (8 - math.sqrt(15)), 15 - 2 * (8 - math.sqrt(15)))
        self.assertAlmostEqual(r["nodes"]["vg_v"], 3.0, places=4)

    def test_ee04_dmos_fixed_positive_vgs(self):
        r = run("EE04")
        self.assertQ(r, "MODEL_VALID", 12.5, 1.0, 8.75)
        self.assertTrue(any("enhancement" in n for n in r["notes"]))
        self.assertEqual(r["warnings"], [])

    def test_ee06_dmos_divider(self):
        r = run("EE06")
        idq = (120 - math.sqrt(9500)) / 2
        self.assertQ(r, "MODEL_VALID", idq, 3 - 0.2 * idq, 15 - 0.7 * idq)
        self.assertGreater(r["q"]["vgs_v"], 0)

    def test_ee07_emos_fixed(self):
        r = run("EE07")
        self.assertQ(r, "MODEL_VALID", 4.0, 4.0, 7.0)

    def test_ee08_emos_divider(self):
        r = run("EE08")
        self.assertQ(r, "MODEL_VALID", 2.0, 4.0, 10.0)

    def test_ee09_emos_feedback(self):
        r = run("EE09")
        self.assertQ(r, "MODEL_VALID", 4.0, 4.0, 4.0)
        self.assertAlmostEqual(r["nodes"]["vg_v"], 4.0, places=4)
        self.assertAlmostEqual(r["nodes"]["vd_v"], 4.0, places=4)

    def test_low_vdd_warning(self):
        r = run("TEST_EE02_LOW_VDD")
        self.assertQ(r, "WARNING", 2.0, -2.0, 0.0)
        self.assertEqual([w["code"] for w in r["warnings"]], ["NON_SATURATION"])
        self.assertFalse(r["model_valid"])
        self.assertFalse(r["operating_point_valid"])

    def test_emos_cutoff(self):
        r = run("TEST_EE07_CUTOFF")
        self.assertQ(r, "CUTOFF", 0.0, 1.5, 15.0)
        self.assertEqual(r["region"], "Cutoff")
        self.assertFalse(r["model_valid"])

    def test_jfet_positive_vgs_warning(self):
        r = run("TEST_EE01_JFET_POS_VGS")
        self.assertQ(r, "WARNING", 12.5, 1.0, 8.75)
        self.assertEqual([w["code"] for w in r["warnings"]], ["JFET_VGS_POSITIVE"])

    def test_fresh_result_changes_with_input(self):
        a = run("EE02")
        b = run("EE02", vdd=20.0)
        self.assertEqual(a["q"]["id_ma"], b["q"]["id_ma"])
        self.assertNotEqual(a["q"]["vds_v"], b["q"]["vds_v"])
        c = run("EE02", rs=2.0)
        self.assertNotEqual(a["q"]["id_ma"], c["q"]["id_ma"])

    def test_rg_has_no_dc_effect(self):
        a = run("EE02", rg=1000.0)
        b = run("EE02", rg=10.0)
        self.assertEqual(a["q"], b["q"])

    def test_invalid_inputs(self):
        p = next(x for x in PRESETS if x["id"] == "EE02")
        base = {"device": "jfet", "bias": "self", **p["values"]}
        for override in ({"vp": 4.0}, {"idss": 0.0}, {"vdd": 0.0}, {"rs": -1.0},
                         {"rd": math.nan}, {"rd": -1.0}):
            with self.assertRaises(InputError):
                analyze({**base, **override})
        with self.assertRaises(InputError):
            analyze({**base, "bias": "feedback"})

    def test_charts_are_separate_physics(self):
        r = run("EE02")
        tc, lc = r["transfer_chart"], r["load_chart"]
        self.assertEqual(tc["x_label"], "V_GS (V)")
        self.assertEqual(lc["x_label"], "V_DS (V)")
        self.assertIn("curve", tc)
        self.assertIn("bias_line", tc)
        self.assertNotIn("curve", lc)
        self.assertEqual(tc["q_point"], [r["q"]["vgs_v"], r["q"]["id_ma"]])
        self.assertEqual(lc["q_point"], [r["q"]["vds_v"], r["q"]["id_ma"]])

    def test_presets_include_ee01_to_ee09_and_tests(self):
        data = presets_payload()
        ids = {p["id"] for p in data["presets"]}
        for n in range(1, 10):
            self.assertIn(f"EE{n:02d}", ids)
        self.assertIn("TEST_EE02_LOW_VDD", ids)


if __name__ == "__main__":
    unittest.main()

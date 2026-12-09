"""Tests for the SRS vs C&E checks.  python -m unittest -v"""
import copy
import unittest

import srs_check as sc
from pathlib import Path

HERE = Path(__file__).parent


def base():
    srs = [dict(sif="SIF-1", description="d", hazard="h", voting="1oo2", sil=1, response_time_s=5,
                safe_state="stopped", bypass="Not permitted in operation", reset="manual", proof_test_interval_months=12,
                initiators=[dict(tag="PT-1A", trip="HH", setpoint=9.5, units="barg"),
                            dict(tag="PT-1B", trip="HH", setpoint=9.5, units="barg")],
                final_elements=[dict(tag="SDV-1", action="close")])]
    ce = [dict(cause=t, sif="SIF-1", trip="HH", setpoint="9.5", units="barg", voting="1oo2", bypass="", note="",
               **{"SDV-1": "C"}) for t in ("PT-1A", "PT-1B")]
    lopa = {"SIF-1": {"sif": "SIF-1", "required_rrf": "50", "process_safety_time_s": "20"}}
    index = {t: dict(tag=t, service="p", lrv="0", urv="10", units="barg") for t in ("PT-1A", "PT-1B")}
    return srs, ce, ["SDV-1"], lopa, index


def rules(docs):
    return sorted({f["rule"] for f in sc.check(*docs)})


class Checks(unittest.TestCase):
    def test_clean_set_has_no_findings(self):
        self.assertEqual(rules(base()), [])

    def test_units_are_converted_not_flagged(self):
        d = base()
        d[0][0]["initiators"][0].update(setpoint=950, units="kPa(g)")
        d[0][0]["initiators"][1].update(setpoint=950, units="kPa(g)")
        self.assertEqual(rules(d), [])

    def test_setpoint_mismatch(self):
        d = base(); d[1][0]["setpoint"] = "9.0"
        self.assertIn("R05", rules(d))

    def test_missing_sif_and_orphan_trip(self):
        d = base(); d[1][0]["sif"] = d[1][1]["sif"] = "SIF-9"
        self.assertTrue({"R01", "R02"} <= set(rules(d)))

    def test_missing_initiator_breaks_voting(self):
        d = base(); d[1].pop()
        self.assertTrue({"R03", "R04"} <= set(rules(d)))

    def test_trip_direction(self):
        d = base(); d[1][0]["trip"] = "LL"
        self.assertIn("R06", rules(d))

    def test_final_element_and_action(self):
        d = base(); d[1][0]["SDV-1"] = ""; d[1][1]["SDV-1"] = "O"
        self.assertTrue({"R07", "R08"} <= set(rules(d)))

    def test_setpoint_outside_range(self):
        d = base(); d[4]["PT-1A"]["urv"] = "9"
        self.assertIn("R09", rules(d))

    def test_sil_band_from_rrf(self):
        d = base(); d[3]["SIF-1"]["required_rrf"] = "150"
        self.assertIn("R10", rules(d))
        self.assertEqual(sc.required_sil(100), 1)
        self.assertEqual(sc.required_sil(100.1), 2)

    def test_response_time_beyond_process_safety_time(self):
        d = base(); d[0][0]["response_time_s"] = 25
        self.assertIn("R11", rules(d))

    def test_bypass_not_permitted(self):
        d = base(); d[1][0]["bypass"] = "MOS-1"
        self.assertIn("R12", rules(d))

    def test_testset_catches_every_rule_defect_and_no_more(self):
        import json
        truth = json.loads((HERE / "testset" / "truth.json").read_text())
        findings = sc.check(*sc.load(HERE / "testset"))
        for d in truth["defects"]:
            hit = any(f["sif"] == d["sif"] and f["category"] in d["cat"] for f in findings)
            self.assertEqual(hit, d["kind"] == "rule", d["id"])
        stray = [f for f in findings if not any(f["sif"] == d["sif"] and f["category"] in d["cat"] for d in truth["defects"])]
        self.assertEqual(stray, [])


if __name__ == "__main__":
    unittest.main()

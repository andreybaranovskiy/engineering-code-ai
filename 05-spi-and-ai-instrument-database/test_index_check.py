import json
import unittest
from pathlib import Path

import fill
import index_check as ic

HERE = Path(__file__).parent
PROC = {ic.key("V-100"): {"id": "V-100", "fluid": "Natural gas", "op_pressure_barg": "6.5", "op_temp_degC": "38",
                          "design_pressure_barg": "12", "design_temp_degC": "85"},
        ic.key("200-PG-2002"): {"id": "200-PG-2002", "fluid": "Natural gas", "op_pressure_barg": "42",
                                "op_temp_degC": "135", "design_pressure_barg": "55", "design_temp_degC": "175"}}
PT = {"tag": "100-PT-1001", "instrument_type": "Pressure transmitter", "service": "V-100 pressure", "pid": "P-1",
      "line_or_equipment": "V-100", "system": "DCS", "io_type": "AI", "lrv": "0", "urv": "10", "units": "barg",
      "fluid": "Natural gas", "design_pressure_barg": "12", "design_temp_degC": "85",
      "process_connection": "1/2 in NPT", "wetted_material": "316L"}


def rules(*rows):
    return {(f.rule, f.tag) for f in ic.check(list(rows), PROC) if f.rule != "C00"}


class Rules(unittest.TestCase):
    def fires(self, rule, *rows, tag="100-PT-1001"):
        self.assertIn((rule, tag), rules(*rows))

    def test_clean(self):
        self.assertEqual(rules(PT, dict(PT, tag="100-PT-1002")), set())

    def test_c01_duplicate(self):
        self.fires("C01", PT, dict(PT))

    def test_c02_format(self):
        self.fires("C02", dict(PT, tag="100-PT1001"), tag="100-PT1001")

    def test_c03_type(self):
        self.fires("C03", dict(PT, instrument_type="Level transmitter"))

    def test_c04_units(self):
        self.fires("C04", dict(PT, units="degC"))

    def test_c05_lrv_urv(self):
        self.fires("C05", dict(PT, lrv="10", urv="0"))

    def test_c06_operating_outside_range(self):
        self.fires("C06", dict(PT, urv="6"))

    def test_c06_not_for_differential_pressure(self):
        pdt = dict(PT, tag="100-PDT-1001", instrument_type="Differential pressure transmitter", urv="250",
                   units="mbar")
        self.assertEqual(rules(pdt), set())

    def test_c07_unknown_line(self):
        self.fires("C07", dict(PT, line_or_equipment="V-110"))

    def test_c07_ids_compare_without_hyphens(self):
        self.assertEqual(rules(dict(PT, line_or_equipment="v 100")), set())

    def test_c08_fluid(self):
        self.fires("C08", dict(PT, fluid="Lube oil"))

    def test_c08_ignores_case(self):
        self.assertEqual(rules(dict(PT, fluid="natural  GAS")), set())

    def test_c09_design(self):
        self.fires("C09", dict(PT, design_temp_degC="65"))

    def test_c10_io_type(self):
        self.fires("C10", dict(PT, io_type="DI"))

    def test_c10_gauge_has_no_io(self):
        pi = dict(PT, tag="100-PI-1001", instrument_type="Pressure gauge", io_type="", system="")
        self.assertEqual(rules(pi), set())

    def test_c11_group(self):
        a, b, c = (dict(PT, tag=f"100-PT-1001{s}") for s in "ABC")
        self.fires("C11", a, b, dict(c, system="SIS"), tag="100-PT-1001C")

    def test_c12_flange_rating(self):
        row = dict(PT, line_or_equipment="200-PG-2002", design_pressure_barg="55", design_temp_degC="175",
                   urv="60", process_connection="DN50 PN40 flange")
        self.fires("C12", row)

    def test_c13_vocabulary(self):
        self.fires("C13", dict(PT, wetted_material="Hastelloy"))

    def test_c00_blank_is_reported_separately(self):
        fs = ic.check([dict(PT, lrv="", wetted_material="")], PROC)
        self.assertEqual([(f.rule, set(f.fields)) for f in fs], [("C00", {"lrv", "wetted_material"})])


class TestSet(unittest.TestCase):
    def test_checker_finds_every_defect_and_nothing_else(self):
        truth = json.loads((HERE / "testset" / "truth.json").read_text(encoding="utf-8"))
        rows, proc = ic.load(HERE / "testset")
        got = {(f.tag, f.rule) for f in ic.check(rows, proc) if f.rule != "C00"}
        self.assertEqual(got, {(d["tag"], d["rule"]) for d in truth["part_a"]["defects"]})


class Fill(unittest.TestCase):
    def test_group_notation(self):
        self.assertEqual(fill.tags_in("Items 4-6 (200-PT-2002A/B/C), and 200-TT-2009."),
                         {"200-PT-2002A", "200-PT-2002B", "200-PT-2002C", "200-TT-2009"})

    def test_retrieve_follows_one_reference(self):
        own, more = fill.retrieve("200-TT-2011")
        self.assertEqual(len(own), 1)
        self.assertEqual(len(more), 1)
        self.assertIn("200-TT-2009", more[0])

    def test_join_fills_from_process_data(self):
        row = dict(PT, line_or_equipment="v 100", fluid="", design_pressure_barg="")
        props = fill.join([row], PROC)
        self.assertEqual(props["100-PT-1001"]["fluid"]["value"], "Natural gas")
        self.assertEqual(set(props["100-PT-1001"]), {"fluid", "design_pressure_barg"})

    def test_gate_rejects_a_quote_that_is_not_in_the_source(self):
        row = dict(PT, wetted_material="")
        ch = fill.gate([row], PROC, {"100-PT-1001": {"wetted_material": {"value": "316L", "evidence": "Wetted 316L"}}},
                       {"100-PT-1001": "Connection 1/2 in NPT. Materials to vendor standard."})
        self.assertFalse(ch[0]["accepted"])

    def test_gate_rejects_a_value_the_rules_reject(self):
        row = dict(PT, urv="", units="")
        props = {"100-PT-1001": {"urv": {"value": 6, "evidence": "range 0-6 barg"},
                                 "units": {"value": "barg", "evidence": "range 0-6 barg"}}}
        ch = {c["field"]: c for c in fill.gate([row], PROC, props, {"100-PT-1001": "Range 0-6 barg."})}
        self.assertFalse(ch["urv"]["accepted"])          # 6.5 barg operating is outside 0-6
        self.assertTrue(ch["units"]["accepted"])

    def test_gate_accepts_a_good_value(self):
        row = dict(PT, wetted_material="")
        ch = fill.gate([row], PROC, {"100-PT-1001": {"wetted_material": {"value": "316L", "evidence": "wetted parts 316L"}}},
                       {"100-PT-1001": "Connection 1/2 in NPT, wetted  parts 316L."})
        self.assertTrue(ch[0]["accepted"])

    def test_quote_by_sentence(self):
        src = "Item 1. 200-PT-2001A. Calibrated range 0 to 10 barg. Wetted parts 316L."
        self.assertTrue(fill.quote_ok("Vendor data book: Wetted parts 316L.", src))
        self.assertTrue(fill.quote_ok("Item 1. 200-PT-2001A. Wetted parts 316L.", src))
        self.assertFalse(fill.quote_ok("Item 1. 200-PT-2001A. Wetted parts 316L.", src, strict=True))
        self.assertFalse(fill.quote_ok("Calibrated range 0 to 16 barg.", src))
        self.assertFalse(fill.quote_ok("", src))

    def test_parse_reads_nulls_as_blank(self):
        got = fill.parse('{"tag": "x", "fields": {"lrv": {"value": null, "evidence": ""}, '
                         '"units": {"value": "barg", "evidence": "0-10 barg"}}}')
        self.assertEqual(got, {"units": {"value": "barg", "evidence": "0-10 barg"}})


if __name__ == "__main__":
    unittest.main()

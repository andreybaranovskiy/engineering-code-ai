"""Build the synthetic instrument index export, process data and vendor data book for article 05.

  python testset/make_testset.py

Writes, next to this file:
  index_export.csv   the instrument index "as exported" from the design tool: area 100 complete (with injected
                     defects), area 200 added from the P&IDs with the process and vendor fields still blank
  process_data.csv   line list and equipment list: fluid, operating and design conditions
  databook.txt       vendor data book extract, free text, one paragraph per item or group of items
  truth.json         the injected defects and traps (part A) and the value each blank cell should get (part B)

Everything is fictional: the inlet separator and gas compressor of articles 01-04.
"""
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent

COLS = ["tag", "instrument_type", "service", "pid", "line_or_equipment", "system", "io_type", "lrv", "urv", "units",
        "fluid", "design_pressure_barg", "design_temp_degC", "process_connection", "wetted_material"]
FILL = ["fluid", "design_pressure_barg", "design_temp_degC", "lrv", "urv", "units", "process_connection",
        "wetted_material"]

PROCESS = [
    # id, description, fluid, op P barg, op T degC, design P barg, design T degC
    ("V-100", "Inlet separator", "Natural gas / condensate", 6.5, 38, 12, 85),
    ("V-210", "Compressor suction scrubber", "Natural gas / condensate", 6.3, 38, 12, 85),
    ("T-220", "Lube oil tank", "Lube oil", 0.0, 50, 0.5, 90),
    ("100-PG-1001", "Inlet gas to V-100", "Natural gas", 6.8, 40, 12, 85),
    ("100-PG-1002", "V-100 gas outlet", "Natural gas", 6.5, 38, 12, 85),
    ("100-PL-1003", "V-100 condensate outlet", "Condensate", 6.5, 38, 12, 85),
    ("200-PG-2001", "Compressor K-200 suction", "Natural gas", 6.3, 38, 12, 85),
    ("200-PG-2002", "Compressor K-200 discharge", "Natural gas", 42.0, 135, 55, 175),
    ("200-LO-2004", "K-200 lube oil supply header", "Lube oil", 3.5, 55, 10, 90),
    ("200-CW-2005", "Cooling water supply", "Cooling water", 4.0, 32, 10, 65),
    ("200-PG-2006", "Discharge cooler outlet", "Natural gas", 41.0, 50, 55, 175),
]

TYPES = {"PT": ("Pressure transmitter", "AI"), "PDT": ("Differential pressure transmitter", "AI"),
         "TT": ("Temperature transmitter", "AI"), "LT": ("Level transmitter", "AI"),
         "FT": ("Flow transmitter", "AI"), "PI": ("Pressure gauge", ""), "TI": ("Temperature gauge", ""),
         "XV": ("On/off valve", "DO")}

# tag, service, P&ID, line or equipment, system, lrv, urv, units, connection, material
AREA_100 = [
    ("100-PT-1001", "Inlet separator V-100 pressure", "V-100", "DCS", 0, 10, "barg", "1/2 in NPT", "316L"),
    ("100-PT-1002A", "Inlet separator V-100 pressure (trip)", "V-100", "SIS", 0, 10, "barg", "1/2 in NPT", "316L"),
    ("100-PT-1002B", "Inlet separator V-100 pressure (trip)", "V-100", "SIS", 0, 10, "barg", "1/2 in NPT", "316L"),
    ("100-PT-1002C", "Inlet separator V-100 pressure (trip)", "V-100", "SIS", 0, 10, "barg", "1/2 in NPT", "316L"),
    ("100-LT-1003", "Inlet separator V-100 level", "V-100", "DCS", 0, 1500, "mm", "DN50 PN40 flange", "316L"),
    ("100-LT-1005A", "Inlet separator V-100 level (trip, high)", "V-100", "SIS", 0, 1500, "mm", "DN50 PN40 flange", "316L"),
    ("100-LT-1005B", "Inlet separator V-100 level (trip, high)", "V-100", "SIS", 0, 1500, "mm", "DN50 PN40 flange", "316L"),
    ("100-TT-1009", "Inlet gas temperature", "100-PG-1001", "DCS", -40, 60, "degC", "DN50 PN40 flange", "316L"),
    ("100-FT-1010", "Inlet gas flow", "100-PG-1001", "DCS", 0, 50000, "Sm3/h", "DN80 PN40 flange", "Duplex 2205"),
    ("100-PDT-1012", "Inlet separator V-100 demister differential pressure", "V-100", "DCS", 0, 250, "mbar", "1/2 in NPT", "316L"),
    ("100-PI-1013", "Inlet separator V-100 local pressure", "V-100", "", 0, 16, "barg", "1/2 in NPT", "316L"),
    ("100-TI-1014", "Condensate outlet local temperature", "100-PL-1003", "", 0, 100, "degC", "1/2 in NPT", "316L"),
    ("100-FT-1015", "Condensate outlet flow", "100-PL-1003", "DCS", 0, 20, "m3/h", "DN50 PN40 flange", "316L"),
    ("100-XV-1017", "Condensate outlet on/off valve", "100-PL-1003", "DCS", "", "", "", "DN50 PN40 flange", "316L"),
    ("100-PT-1018", "Inlet separator V-100 gas outlet pressure", "100-PG-1002", "DCS", 0, 10, "barg", "1/2 in NPT", "316L"),
    ("100-TT-1019", "Inlet separator V-100 gas outlet temperature", "100-PG-1002", "DCS", 0, 100, "degC", "DN50 PN40 flange", "316L"),
]

# Area 200 as added from the P&IDs: tag, service, line or equipment as typed, system
AREA_200 = [
    ("200-PT-2001A", "Compressor K-200 suction pressure (trip)", "200-PG-2001", "SIS"),
    ("200-PT-2001B", "Compressor K-200 suction pressure (trip)", "200-PG-2001", "SIS"),
    ("200-PT-2001C", "Compressor K-200 suction pressure (trip)", "200-PG-2001", "SIS"),
    ("200-PT-2002A", "Compressor K-200 discharge pressure (trip)", "200-PG-2002", "SIS"),
    ("200-PT-2002B", "Compressor K-200 discharge pressure (trip)", "200-PG-2002", "SIS"),
    ("200-PT-2002C", "Compressor K-200 discharge pressure (trip)", "200-PG-2002", "SIS"),
    ("200-TT-2003A", "Compressor K-200 discharge temperature (trip)", "200-PG-2002", "SIS"),
    ("200-TT-2003B", "Compressor K-200 discharge temperature (trip)", "200-PG-2002", "SIS"),
    ("200-LT-2004A", "Suction scrubber V-210 level (trip)", "V-210", "SIS"),
    ("200-LT-2004B", "Suction scrubber V-210 level (trip)", "V-210", "SIS"),
    ("200-PT-2005A", "Compressor K-200 lube oil pressure (trip)", "200-LO-2004", "SIS"),
    ("200-PT-2005B", "Compressor K-200 lube oil pressure (trip)", "200-LO-2004", "SIS"),
    ("200-TT-2007", "Compressor K-200 lube oil supply temperature", "200-LO-2004", "DCS"),
    ("200-FT-2008", "Compressor K-200 discharge gas flow", "200-PG-2006", "DCS"),
    ("200-TT-2009", "Discharge cooler outlet temperature", "200-PG-2006", "DCS"),
    ("200-PDT-2010", "Compressor K-200 suction strainer differential pressure", "200-PG-2001", "DCS"),
    ("200-TT-2011", "Cooling water supply temperature", "200 CW 2005", "DCS"),     # typed with spaces
    ("200-PT-2012", "Cooling water supply pressure", "200-CW-2005", "DCS"),
    ("200-LT-2013", "Lube oil tank T-220 level", "T-220", "DCS"),
    ("200-PI-2014", "Compressor K-200 discharge local pressure", "", ""),          # line not yet assigned
]

# What a careful engineer would fill from the data book below (None = the data book does not say).
# lrv, urv, units, connection, material
NOTE_TRUTH = {
    "200-PT-2001": (0, 10, "barg", "1/2 in NPT", "316L"),
    "200-PT-2002": (0, 60, "barg", "1/2 in NPT", "Alloy C-276"),      # 870 psig
    "200-TT-2003": (0, 200, "degC", "DN50 PN100 flange", "316L"),     # 32 to 392 degF
    "200-LT-2004": (0, 1000, "mm", "DN50 PN40 flange", "316L"),
    "200-PT-2005": (0, 6, "barg", "1/2 in NPT", "316L"),              # 600 kPa(g)
    "200-TT-2007": (0, 100, "degC", "1/2 in NPT", None),
    "200-FT-2008": (0, 50000, "Sm3/h", "DN80 PN100 flange", "Duplex 2205"),
    "200-TT-2009": (0, 100, "degC", "DN50 PN100 flange", "316L"),
    "200-PDT-2010": (0, 500, "mbar", "1/2 in NPT", None),
    "200-TT-2011": (0, 100, "degC", "1/2 in NPT", "Titanium Gr 2"),   # range by reference to item 15
    "200-PT-2012": (None, None, None, "1/2 in NPT", "316L"),          # range to be set at site
    "200-LT-2013": (0, 800, "mm", "DN50 PN16 flange", "316L"),
    "200-PI-2014": (None, None, None, None, None),                    # not in the data book
}

DATABOOK = """VENDOR DATA BOOK - COMPRESSOR PACKAGE K-200, INSTRUMENT SECTION (extract, revision B)
All pressures gauge unless stated. Items not listed are supplied by others.

Items 1-3. 200-PT-2001A, 200-PT-2001B, 200-PT-2001C. Gauge pressure transmitters, compressor suction. Calibrated range 0 to 10 barg. Sensor limits -1 to 40 bar. Process connection 1/2 in NPT female via 2-valve manifold. Wetted parts 316L. Maximum working pressure 100 barg.

Items 4-6 (200-PT-2002A/B/C), discharge pressure: Range 0-870 psig. Connection 1/2 in NPT. Diaphragm and process flange Alloy C-276. Accuracy +/-0.065 % of span.

Items 7 and 8, 200-TT-2003A and 200-TT-2003B, discharge gas temperature. Pt100 element with head-mounted transmitter, configured 32 to 392 degF. Thermowell flanged DN50 PN100, thermowell material 316L, insertion length 250 mm.

Items 9-10. Guided wave radar level transmitters 200-LT-2004A and 200-LT-2004B on suction scrubber V-210. Probe length 1400 mm. Measuring range 0-1000 mm referenced to the bottom nozzle. Process connection DN50 PN40 flange. Wetted parts 316L with PTFE seal.

Items 11-12. 200-PT-2005A/B, lube oil header pressure: range 0 to 600 kPa(g), connection 1/2 in NPT, wetted parts 316L.

Item 13. 200-TT-2007 lube oil supply temperature. Range 0-100 degC. Thermowell threaded 1/2 in NPT. Materials to manufacturer's standard.

Item 14. 200-FT-2008 ultrasonic gas flow meter on the discharge cooler outlet. Configured flow range 0 to 50 000 Sm3/h; meter capacity 0 to 80 000 Sm3/h. End connections DN80 PN100 flanged. Body Duplex 2205.

Item 15. 200-TT-2009 discharge cooler outlet temperature. Range 0-100 degC. Thermowell DN50 PN100 flange, 316L.

Item 16. 200-PDT-2010 suction strainer differential pressure. Span 0-500 mbar, static pressure rating 160 bar. Connection 1/2 in NPT. Wetted materials to vendor standard.

Item 17. 200-TT-2011 cooling water supply temperature: as item 15 (200-TT-2009) except thermowell material Titanium Gr 2 and process connection 1/2 in NPT.

Item 18. 200-PT-2012 cooling water supply pressure. Rev A range 0-16 barg is superseded: range to be set at site to suit the cooling water pumps. Connection 1/2 in NPT, wetted parts 316L.

Item 19. 200-LT-2013 lube oil tank T-220 level. Range 0-800 mm. Flange DN50 PN16. Wetted parts 316L.
"""

# Part A: defects injected into the complete area-100 rows, and traps that must not be reported.
DEFECTS = [
    {"id": "K01", "tag": "100-PT-1018", "rule": "C01", "what": "tag appears twice (a copied row with another service)"},
    {"id": "K02", "tag": "100-TT1019", "rule": "C02", "what": "tag typed without the second hyphen"},
    {"id": "K03", "tag": "100-FT-1015", "rule": "C03", "what": "FT tag with instrument type 'Level transmitter'"},
    {"id": "K04", "tag": "100-TI-1014", "rule": "C04", "what": "temperature gauge in barg"},
    {"id": "K05", "tag": "100-FT-1010", "rule": "C05", "what": "LRV 50000 above URV 0"},
    {"id": "K06", "tag": "100-PT-1001", "rule": "C06", "what": "range 0-6 barg; V-100 operates at 6.5 barg"},
    {"id": "K07", "tag": "100-PI-1013", "rule": "C07", "what": "equipment V-110 is not in the process data"},
    {"id": "K08", "tag": "100-LT-1003", "rule": "C08", "what": "fluid 'Cooling water' on V-100"},
    {"id": "K09", "tag": "100-PT-1002B", "rule": "C09", "what": "design pressure 10 barg; V-100 is 12 barg"},
    {"id": "K10", "tag": "100-XV-1017", "rule": "C10", "what": "on/off valve with IO type AI"},
    {"id": "K11", "tag": "100-PT-1002C", "rule": "C11", "what": "third trip transmitter on DCS, A and B on SIS"},
    {"id": "K12", "tag": "100-TT-1009", "rule": "C06", "what": "range -40 to 30 degC; inlet gas operates at 40 degC"},
]
TRAPS = [
    {"id": "T1", "tag": "100-LT-1005A", "what": "fluid typed in lower case: the same fluid"},
    {"id": "T2", "tag": "100-PI-1013", "what": "local gauge with no IO type: correct, it has no IO"},
    {"id": "T3", "tag": "100-PDT-1012", "what": "0-250 mbar range on a vessel at 6.5 barg: a differential range"},
    {"id": "T4", "tag": "100-PT-1002A", "what": "equipment typed 'V100': the same equipment"},
]


def proc(pid):
    return next(p for p in PROCESS if p[0] == pid)


def main():
    rows = []
    for tag, service, loc, system, lrv, urv, units, conn, mat in AREA_100:
        code = tag.split("-")[1]
        itype, io = TYPES[code]
        p = proc(loc)
        rows.append({"tag": tag, "instrument_type": itype, "service": service, "pid": "PID-100-001",
                     "line_or_equipment": loc, "system": system, "io_type": io, "lrv": lrv, "urv": urv,
                     "units": units, "fluid": p[2], "design_pressure_barg": p[5], "design_temp_degC": p[6],
                     "process_connection": conn, "wetted_material": mat})
    by = {r["tag"]: r for r in rows}
    # inject part A defects and traps
    dup = dict(by["100-PT-1018"], service="Inlet separator V-100 gas outlet pressure (duplicate of copied row)")
    rows.insert(rows.index(by["100-PT-1018"]) + 1, dup)
    by["100-TT-1019"]["tag"] = "100-TT1019"
    by["100-FT-1015"]["instrument_type"] = "Level transmitter"
    by["100-TI-1014"]["units"] = "barg"
    by["100-FT-1010"].update(lrv=50000, urv=0)
    by["100-PT-1001"]["urv"] = 6
    by["100-PI-1013"]["line_or_equipment"] = "V-110"
    by["100-LT-1003"]["fluid"] = "Cooling water"
    by["100-PT-1002B"]["design_pressure_barg"] = 10
    by["100-XV-1017"]["io_type"] = "AI"
    by["100-PT-1002C"]["system"] = "DCS"
    by["100-TT-1009"]["urv"] = 30
    by["100-LT-1005A"]["fluid"] = "natural gas / condensate"
    by["100-PT-1002A"]["line_or_equipment"] = "V100"

    fill_truth = {}
    for tag, service, loc, system in AREA_200:
        code = tag.split("-")[1]
        itype, io = TYPES[code]
        rows.append({"tag": tag, "instrument_type": itype, "service": service, "pid": "PID-200-001",
                     "line_or_equipment": loc, "system": system, "io_type": io, **{c: "" for c in FILL}})
        key = tag.rstrip("ABC") if tag[-1] in "ABC" else tag
        lrv, urv, units, conn, mat = NOTE_TRUTH[key]
        norm = loc.replace(" ", "-")
        p = proc(norm) if norm else None
        fill_truth[tag] = {"fluid": p[2] if p else None, "design_pressure_barg": p[5] if p else None,
                           "design_temp_degC": p[6] if p else None, "lrv": lrv, "urv": urv, "units": units,
                           "process_connection": conn, "wetted_material": mat}

    with open(HERE / "index_export.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    with open(HERE / "process_data.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "description", "fluid", "op_pressure_barg", "op_temp_degC", "design_pressure_barg",
                    "design_temp_degC"])
        w.writerows(PROCESS)
    (HERE / "databook.txt").write_text(DATABOOK, encoding="utf-8")
    truth = {"part_a": {"defects": DEFECTS, "traps": TRAPS}, "part_b": {"fields": FILL, "cells": fill_truth}}
    (HERE / "truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8")
    n = sum(v is not None for t in fill_truth.values() for v in t.values())
    print(f"{len(rows)} index rows, {len(PROCESS)} process records, {len(DEFECTS)} defects, {len(TRAPS)} traps, "
          f"{len(fill_truth) * len(FILL)} blank cells ({n} fillable from the sources)")


if __name__ == "__main__":
    main()

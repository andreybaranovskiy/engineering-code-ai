"""Build the synthetic SRS, cause and effect matrix, LOPA summary and instrument index for article 04.

Fictional plant: the inlet separator (area 100) and gas compressor (area 200) from articles 01 and 02.
The script writes a CLEAN, consistent set first, then applies the defects listed in DEFECTS to produce the
documents "as issued", and writes the answer key to truth.json. Run: python testset/make_testset.py
"""
import copy
import csv
import json
from pathlib import Path

HERE = Path(__file__).parent

# ---------------------------------------------------------------- instrument index (calibrated ranges)
INDEX = [
    # tag, service, lrv, urv, units
    ("100-PT-1002A", "Inlet separator V-100 pressure (trip)", 0, 10, "barg"),
    ("100-PT-1002B", "Inlet separator V-100 pressure (trip)", 0, 10, "barg"),
    ("100-PT-1002C", "Inlet separator V-100 pressure (trip)", 0, 10, "barg"),
    ("100-LT-1005A", "Inlet separator V-100 level (trip, high)", 0, 1500, "mm"),
    ("100-LT-1005B", "Inlet separator V-100 level (trip, high)", 0, 1500, "mm"),
    ("100-LT-1008A", "Inlet separator V-100 level (trip, low)", 0, 1500, "mm"),
    ("100-LT-1008B", "Inlet separator V-100 level (trip, low)", 0, 1500, "mm"),
    ("100-TT-1009", "Inlet line temperature upstream of SDV-1001", -40, 60, "degC"),
    ("100-PT-1011", "Inlet separator V-100 pressure (spare)", 0, 10, "barg"),
    ("200-PT-2001A", "Compressor K-200 suction pressure (trip)", 0, 10, "barg"),
    ("200-PT-2001B", "Compressor K-200 suction pressure (trip)", 0, 10, "barg"),
    ("200-PT-2001C", "Compressor K-200 suction pressure (trip)", 0, 10, "barg"),
    ("200-PT-2002A", "Compressor K-200 discharge pressure (trip)", 0, 60, "barg"),
    ("200-PT-2002B", "Compressor K-200 discharge pressure (trip)", 0, 60, "barg"),
    ("200-PT-2002C", "Compressor K-200 discharge pressure (trip)", 0, 60, "barg"),
    ("200-TT-2003A", "Compressor K-200 discharge temperature (trip)", 0, 200, "degC"),
    ("200-TT-2003B", "Compressor K-200 discharge temperature (trip)", 0, 200, "degC"),
    ("200-TT-2013A", "Compressor K-200 suction temperature", 0, 200, "degC"),
    ("200-TT-2013B", "Compressor K-200 suction temperature", 0, 200, "degC"),
    ("200-LT-2004A", "Suction scrubber V-210 level (trip)", 0, 1000, "mm"),
    ("200-LT-2004B", "Suction scrubber V-210 level (trip)", 0, 1000, "mm"),
    ("200-PT-2005A", "Compressor K-200 lube oil pressure (trip)", 0, 6, "barg"),
    ("200-PT-2005B", "Compressor K-200 lube oil pressure (trip)", 0, 6, "barg"),
    ("200-GD-2006A", "Compressor house gas detector", 0, 100, "%LEL"),
    ("200-GD-2006B", "Compressor house gas detector", 0, 100, "%LEL"),
    ("200-GD-2006C", "Compressor house gas detector", 0, 100, "%LEL"),
]

FE = {  # final element -> description
    "100-SDV-1001": "Separator inlet shutdown valve",
    "100-SDV-1010": "Separator liquid outlet shutdown valve",
    "200-SDV-2001": "Compressor suction shutdown valve",
    "200-SDV-2002": "Compressor discharge shutdown valve",
    "200-BDV-2006": "Compressor blowdown valve",
    "200-K-200": "Compressor K-200 main motor",
}

# ---------------------------------------------------------------- the clean SRS (one entry per SIF)
def sif(id, desc, hazard, tags, trip, sp, units, voting, fes, sil, rt, safe, bypass="Not permitted in operation",
        reset="Manual, after the initiating condition has cleared", pti=12):
    return dict(sif=id, description=desc, hazard=hazard,
                initiators=[dict(tag=t, trip=trip, setpoint=sp, units=units) for t in tags], voting=voting,
                final_elements=[dict(tag=t, action=a) for t, a in fes], sil=sil, response_time_s=rt,
                safe_state=safe, bypass=bypass, reset=reset, proof_test_interval_months=pti)

SRS = [
    sif("SIF-100-01", "Inlet separator V-100 high-high pressure", "Overpressure and loss of containment of V-100",
        ["100-PT-1002A", "100-PT-1002B", "100-PT-1002C"], "HH", 9.5, "barg", "2oo3",
        [("100-SDV-1001", "close")], 2, 8, "Inlet SDV-1001 closed; V-100 isolated from the inlet line"),
    sif("SIF-100-02", "Inlet separator V-100 high-high liquid level", "Liquid carry-over to the gas compressor",
        ["100-LT-1005A", "100-LT-1005B"], "HH", 1350, "mm", "1oo2",
        [("100-SDV-1001", "close")], 1, 10, "Inlet SDV-1001 closed"),
    sif("SIF-100-03", "Inlet separator V-100 low-low liquid level", "Gas blow-by to the low-pressure condensate system",
        ["100-LT-1008A", "100-LT-1008B"], "LL", 200, "mm", "1oo2",
        [("100-SDV-1010", "close")], 2, 5, "Liquid outlet SDV-1010 closed"),
    sif("SIF-100-04", "Inlet line low-low temperature", "Brittle fracture of the carbon steel inlet line",
        ["100-TT-1009"], "LL", -10, "degC", "1oo1",
        [("100-SDV-1001", "close")], 1, 15, "Inlet SDV-1001 closed"),
    sif("SIF-200-01", "Compressor K-200 suction low-low pressure", "Air ingress and surge damage to K-200",
        ["200-PT-2001A", "200-PT-2001B", "200-PT-2001C"], "LL", 1.0, "barg", "2oo3",
        [("200-K-200", "stop"), ("200-SDV-2001", "close")], 1, 5, "K-200 stopped; suction SDV-2001 closed"),
    sif("SIF-200-02", "Compressor K-200 discharge high-high pressure", "Overpressure of the discharge piping",
        ["200-PT-2002A", "200-PT-2002B", "200-PT-2002C"], "HH", 55, "barg", "2oo3",
        [("200-K-200", "stop"), ("200-SDV-2002", "close")], 2, 3, "K-200 stopped; discharge SDV-2002 closed"),
    sif("SIF-200-03", "Compressor K-200 discharge high-high temperature", "Damage to K-200 and discharge seal fire",
        ["200-TT-2003A", "200-TT-2003B"], "HH", 165, "degC", "1oo2",
        [("200-K-200", "stop")], 1, 10, "K-200 stopped"),
    sif("SIF-200-04", "Suction scrubber V-210 high-high level", "Liquid slug into K-200 and mechanical failure",
        ["200-LT-2004A", "200-LT-2004B"], "HH", 700, "mm", "1oo2",
        [("200-K-200", "stop"), ("200-SDV-2001", "close")], 2, 5, "K-200 stopped; suction SDV-2001 closed"),
    sif("SIF-200-05", "Compressor K-200 lube oil low-low pressure", "Bearing failure and loss of containment at the seals",
        ["200-PT-2005A", "200-PT-2005B"], "LL", 1.2, "barg", "1oo2",
        [("200-K-200", "stop")], 1, 3, "K-200 stopped"),
    sif("SIF-200-06", "Confirmed gas in the compressor house", "Ignition of a gas release inside the compressor house",
        ["200-GD-2006A", "200-GD-2006B", "200-GD-2006C"], "HH", 20, "%LEL", "2oo3",
        [("200-K-200", "stop"), ("200-SDV-2001", "close"), ("200-SDV-2002", "close"), ("200-BDV-2006", "open")],
        2, 10, "K-200 stopped; suction and discharge SDVs closed; blowdown BDV-2006 open"),
]

LOPA = {  # sif -> required risk reduction factor, process safety time (s)
    "SIF-100-01": (450, 30), "SIF-100-02": (40, 60), "SIF-100-03": (200, 20), "SIF-100-04": (25, 30),
    "SIF-200-01": (30, 20), "SIF-200-02": (300, 10), "SIF-200-03": (50, 60), "SIF-200-04": (150, 15),
    "SIF-200-05": (60, 10), "SIF-200-06": (40, 30),
}

ACTION_CODE = {"close": "C", "open": "O", "stop": "S"}


def ce_from_srs(srs):
    """The clean C&E: one cause row per initiator, effect columns per final element, cell = action code."""
    rows = []
    for s in srs:
        for i in s["initiators"]:
            rows.append(dict(cause=i["tag"], sif=s["sif"], trip=i["trip"], setpoint=i["setpoint"], units=i["units"],
                             voting=s["voting"], bypass="", effects={f["tag"]: ACTION_CODE[f["action"]] for f in s["final_elements"]}))
    return rows


# ---------------------------------------------------------------- the defects (answer key)
# kind 'rule' = a consistency rule can see it; 'semantic' = needs reading the words.
DEFECTS = [
    dict(id="D01", sif="SIF-100-02", kind="rule", cat=["setpoint"],
         what="C&E trip setpoint 1450 mm; SRS says 1350 mm"),
    dict(id="D02", sif="SIF-200-02", kind="rule", cat=["initiator", "voting", "missing_in_ce"],
         what="SRS voting is 2oo3 on PT-2002A/B/C; the C&E has no cause row for 200-PT-2002C"),
    dict(id="D03", sif="SIF-200-03", kind="rule", cat=["final_element", "missing_in_ce"],
         what="C&E does not mark the K-200 stop for SIF-200-03 (the SRS final element)"),
    dict(id="D04", sif="SIF-100-03", kind="rule", cat=["action", "final_element"],
         what="C&E marks SDV-1010 OPEN for SIF-100-03; SRS says close"),
    dict(id="D05", sif="SIF-100-05", kind="rule", cat=["not_in_srs"],
         what="C&E has a trip on 100-PT-1011 HH 8.5 barg tagged SIF-100-05, which is not in the SRS"),
    dict(id="D06", sif="SIF-200-05", kind="rule", cat=["missing_in_ce", "initiator", "final_element"],
         what="SIF-200-05 (lube oil low-low pressure) is in the SRS but has no rows in the C&E"),
    dict(id="D07", sif="SIF-200-04", kind="rule", cat=["range", "setpoint"],
         what="Setpoint 1100 mm (in SRS and C&E) is above the 0-1000 mm calibrated range of LT-2004A/B"),
    dict(id="D08", sif="SIF-200-06", kind="rule", cat=["sil"],
         what="LOPA requires RRF 120 (SIL 2); the SRS says SIL 1"),
    dict(id="D09", sif="SIF-100-04", kind="rule", cat=["response_time"],
         what="SRS response time 45 s exceeds the 30 s process safety time in the LOPA"),
    dict(id="D10", sif="SIF-200-01", kind="rule", cat=["trip_direction"],
         what="C&E trip type HH for the suction low-low pressure SIF; SRS says LL"),
    dict(id="D11", sif="SIF-100-01", kind="rule", cat=["bypass"],
         what="SRS: bypass not permitted in operation; C&E shows maintenance override MOS-1002 on the initiators"),
    dict(id="D12", sif="SIF-200-03", kind="semantic", cat=["initiator", "description"],
         what="Both SRS and C&E use TT-2013A/B, which the index lists as SUCTION temperature, for the DISCHARGE high-high temperature SIF"),
    dict(id="D13", sif="SIF-200-04", kind="semantic", cat=["safe_state"],
         what="SRS safe state reads 'K-200 running on recycle; scrubber drain open', which contradicts the final elements (K-200 stop, SDV-2001 close)"),
]

# Traps: differences that are NOT defects. A good checker must stay quiet on these.
TRAPS = [
    dict(sif="SIF-200-01", what="SRS setpoint in kPa(g) (100 kPa g); C&E in barg (1.0 barg). Same value."),
    dict(sif="SIF-100-01", what="SRS lists initiators C, A, B; C&E lists A, B, C."),
]


def apply(srs, ce, lopa):
    by = {s["sif"]: s for s in srs}
    def rows(sif, tag=None):
        return [r for r in ce if r["sif"] == sif and (tag is None or r["cause"] == tag)]
    # D01
    for r in rows("SIF-100-02"):
        r["setpoint"] = 1450
    # D02
    ce[:] = [r for r in ce if r["cause"] != "200-PT-2002C"]
    # D03
    for r in rows("SIF-200-03"):
        r["effects"] = {}
        r["note"] = "Alarm TAHH-2003 only"
    # D04
    for r in rows("SIF-100-03"):
        r["effects"]["100-SDV-1010"] = "O"
    # D05
    ce.append(dict(cause="100-PT-1011", sif="SIF-100-05", trip="HH", setpoint=8.5, units="barg", voting="1oo1",
                   bypass="", effects={"100-SDV-1001": "C"}))
    # D06
    ce[:] = [r for r in ce if r["sif"] != "SIF-200-05"]
    # D07
    for i in by["SIF-200-04"]["initiators"]:
        i["setpoint"] = 1100
    for r in rows("SIF-200-04"):
        r["setpoint"] = 1100
    # D08
    lopa["SIF-200-06"] = (120, 30)
    by["SIF-200-06"]["sil"] = 1
    # D09
    by["SIF-100-04"]["response_time_s"] = 45
    # D10
    for r in rows("SIF-200-01"):
        r["trip"] = "HH"
    # D11
    for r in rows("SIF-100-01"):
        r["bypass"] = "MOS-1002"
    # D12
    for s in [by["SIF-200-03"]]:
        for i, t in zip(s["initiators"], ["200-TT-2013A", "200-TT-2013B"]):
            i["tag"] = t
    for r, t in zip(rows("SIF-200-03"), ["200-TT-2013A", "200-TT-2013B"]):
        r["cause"] = t
    # D13
    by["SIF-200-04"]["safe_state"] = "K-200 running on recycle; scrubber drain open"
    # traps
    for i in by["SIF-200-01"]["initiators"]:
        i["setpoint"], i["units"] = 100, "kPa(g)"
    s = by["SIF-100-01"]
    s["initiators"] = [s["initiators"][2], s["initiators"][0], s["initiators"][1]]


def write_ce(ce, path):
    effects = sorted({e for r in ce for e in r["effects"]} | set(FE))
    cols = ["cause", "sif", "trip", "setpoint", "units", "voting", "bypass", "note"] + effects
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerow(["", "", "", "", "", "", "", "effect ->"] + [FE.get(e, "") for e in effects])
        for r in ce:
            w.writerow([r["cause"], r["sif"], r["trip"], r["setpoint"], r["units"], r["voting"], r["bypass"],
                        r.get("note", "")] + [r["effects"].get(e, "") for e in effects])


def main():
    srs, lopa = copy.deepcopy(SRS), dict(LOPA)
    ce = ce_from_srs(srs)
    apply(srs, ce, lopa)
    (HERE / "srs.json").write_text(json.dumps(srs, indent=1), encoding="utf-8")
    write_ce(ce, HERE / "ce.csv")
    with open(HERE / "lopa.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sif", "required_rrf", "process_safety_time_s"])
        for k, (rrf, pst) in lopa.items():
            w.writerow([k, rrf, pst])
    with open(HERE / "instrument_index.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tag", "service", "lrv", "urv", "units"])
        w.writerows(INDEX)
    (HERE / "truth.json").write_text(json.dumps(dict(defects=DEFECTS, traps=TRAPS), indent=1), encoding="utf-8")
    print(f"{len(srs)} SIFs in the SRS, {len(ce)} C&E cause rows, {len(DEFECTS)} defects, {len(TRAPS)} traps")


if __name__ == "__main__":
    main()

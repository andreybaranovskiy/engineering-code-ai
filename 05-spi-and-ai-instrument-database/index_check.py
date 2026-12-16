"""Check an instrument index exported from the design tool, against itself and the process data.

  python index_check.py                       the export in testset/
  python index_check.py --dir yourfolder      your own index_export.csv and process_data.csv

Standard library only. Rules read; they never fix. Every finding names the tag, the rule and the fields it
concerns, so the same rules can decide which proposed values may go into an import file (see fill.py).
"""
import argparse
import csv
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).parent

TAG = re.compile(r"^\d{3}-[A-Z]{2,4}-\d{4}[A-Z]?$")
TYPE_OF = {"PT": "Pressure transmitter", "PDT": "Differential pressure transmitter", "TT": "Temperature transmitter",
           "LT": "Level transmitter", "FT": "Flow transmitter", "PI": "Pressure gauge", "TI": "Temperature gauge",
           "XV": "On/off valve"}
IO_OF = {"PT": "AI", "PDT": "AI", "TT": "AI", "LT": "AI", "FT": "AI", "PI": "", "TI": "", "XV": "DO"}
UNITS_OF = {"P": {"barg"}, "PD": {"mbar"}, "T": {"degC"}, "L": {"mm"}, "F": {"Sm3/h", "m3/h", "kg/h"}}
CONNECTIONS = {"1/2 in NPT", "DN50 PN16 flange", "DN50 PN40 flange", "DN50 PN100 flange", "DN80 PN40 flange",
               "DN80 PN100 flange"}
MATERIALS = {"316L", "Alloy C-276", "Duplex 2205", "Titanium Gr 2"}
REQUIRED = ["fluid", "design_pressure_barg", "design_temp_degC", "process_connection", "wetted_material"]
RANGED = ("PT", "PDT", "TT", "LT", "FT", "PI", "TI")


@dataclass(frozen=True)
class Finding:
    rule: str
    tag: str
    fields: tuple
    msg: str


def num(v):
    v = str(v).strip()
    return float(v) if v else None


def key(s):
    """Line and equipment ids compare without spaces, hyphens or case: '200 CW 2005' is 200-CW-2005."""
    return re.sub(r"[^A-Z0-9]", "", str(s).upper())


def same_text(a, b):
    return " ".join(str(a).split()).lower() == " ".join(str(b).split()).lower()


def code(tag):
    parts = tag.split("-")
    return parts[1] if len(parts) == 3 else re.sub(r"[^A-Z]", "", tag)


def variable(c):
    return "PD" if c.startswith("PD") else c[0]


def load(d):
    d = Path(d)
    with open(d / "index_export.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    with open(d / "process_data.csv", newline="", encoding="utf-8") as f:
        proc = {key(r["id"]): r for r in csv.DictReader(f)}
    return rows, proc


def check(rows, proc, fluids=None):
    out = []
    flag = lambda rule, tag, fields, msg: out.append(Finding(rule, tag, tuple(fields), msg))
    fluids = fluids or {p["fluid"] for p in proc.values()}

    for tag, n in Counter(r["tag"] for r in rows).items():
        if n > 1:
            flag("C01", tag, ["tag"], f"tag appears {n} times")
    for r in rows:
        tag, c = r["tag"], code(r["tag"])
        if not TAG.match(tag):
            flag("C02", tag, ["tag"], "tag does not match NNN-AAA-NNNN[A]")
        want = TYPE_OF.get(c)
        if want and r["instrument_type"] != want:
            flag("C03", tag, ["instrument_type"], f"{c} tag with type '{r['instrument_type']}', expected '{want}'")
        if c in IO_OF and r["io_type"] != IO_OF[c]:
            flag("C10", tag, ["io_type"], f"IO type '{r['io_type']}', expected '{IO_OF[c] or 'none'}'")
        blank = [f for f in REQUIRED + (["lrv", "urv", "units"] if c in RANGED else []) if not str(r[f]).strip()]
        if blank:
            flag("C00", tag, blank, "blank: " + ", ".join(blank))

        lrv, urv, units = num(r["lrv"]), num(r["urv"]), r["units"].strip()
        if units and c in RANGED and units not in UNITS_OF[variable(c)]:
            flag("C04", tag, ["units"], f"units '{units}' for a {variable(c)} measurement")
        if lrv is not None and urv is not None and lrv >= urv:
            flag("C05", tag, ["lrv", "urv"], f"LRV {lrv:g} is not below URV {urv:g}")

        loc = r["line_or_equipment"].strip()
        p = proc.get(key(loc)) if loc else None
        if loc and p is None:
            flag("C07", tag, ["line_or_equipment"], f"'{loc}' is not in the process data")
        if p:
            if r["fluid"].strip() and not same_text(r["fluid"], p["fluid"]):
                flag("C08", tag, ["fluid"], f"fluid '{r['fluid']}', process data '{p['fluid']}'")
            for f, pf in (("design_pressure_barg", "design_pressure_barg"), ("design_temp_degC", "design_temp_degC")):
                if str(r[f]).strip() and num(r[f]) != num(p[pf]):
                    flag("C09", tag, [f], f"{f} {r[f]}, process data {p[pf]}")
            # the operating value must be inside the calibrated range (gauge pressure and temperature only)
            op = {"P": "op_pressure_barg", "T": "op_temp_degC"}.get(variable(c))
            if op and lrv is not None and urv is not None and lrv < urv and units in UNITS_OF[variable(c)]:
                v = num(p[op])
                if not lrv <= v <= urv:
                    flag("C06", tag, ["lrv", "urv"], f"operating {v:g} {units} outside range {lrv:g}-{urv:g}")

        conn, mat = r["process_connection"].strip(), r["wetted_material"].strip()
        if conn and conn not in CONNECTIONS:
            flag("C13", tag, ["process_connection"], f"connection '{conn}' is not in the project list")
        if mat and mat not in MATERIALS:
            flag("C13", tag, ["wetted_material"], f"material '{mat}' is not in the project list")
        if r["fluid"].strip() and not any(same_text(r["fluid"], f) for f in fluids):
            flag("C13", tag, ["fluid"], f"fluid '{r['fluid']}' is not in the process data")
        if units and units not in set().union(*UNITS_OF.values()):
            flag("C13", tag, ["units"], f"units '{units}' are not in the project list")
        m = re.search(r"PN(\d+)", conn)
        dp = num(r["design_pressure_barg"]) if str(r["design_pressure_barg"]).strip() else None
        if m and dp is not None and int(m.group(1)) < dp:
            flag("C12", tag, ["process_connection", "design_pressure_barg"],
                 f"{conn} below design pressure {dp:g} barg (screening only: no temperature derating)")

    # C11: transmitters of one redundant group (A/B/C) must agree on system, IO type, range and units
    groups = defaultdict(list)
    for r in rows:
        if re.match(r"^\d{3}-[A-Z]+-\d{4}[A-Z]$", r["tag"]):
            groups[r["tag"][:-1]].append(r)
    for g, members in groups.items():
        if len(members) < 2:
            continue
        for f in ("system", "io_type", "lrv", "urv", "units"):
            vals = [str(m[f]).strip() for m in members if str(m[f]).strip()]
            if len(set(vals)) < 2:
                continue
            common = Counter(vals).most_common()
            tie = len(common) > 1 and common[0][1] == common[1][1]
            for m in members:
                v = str(m[f]).strip()
                if v and (tie or v != common[0][0]):
                    flag("C11", m["tag"], [f], f"{f} '{v}' differs from the rest of group {g}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=HERE / "testset")
    ap.add_argument("--all", action="store_true", help="also list C00 (blank fields)")
    a = ap.parse_args()
    rows, proc = load(a.dir)
    fs = check(rows, proc)
    for f in sorted(fs, key=lambda f: (f.rule, f.tag)):
        if f.rule != "C00" or a.all:
            print(f"{f.rule}  {f.tag:14} {f.msg}")
    blanks = [f for f in fs if f.rule == "C00"]
    print(f"\n{len(rows)} rows, {len(fs) - len(blanks)} findings, "
          f"{len(blanks)} rows with blank fields ({sum(len(f.fields) for f in blanks)} cells)")
    raise SystemExit(1 if len(fs) > len(blanks) else 0)


if __name__ == "__main__":
    main()

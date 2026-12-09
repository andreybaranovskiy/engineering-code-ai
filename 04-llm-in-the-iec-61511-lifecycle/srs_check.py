"""Deterministic consistency checks between a SIS safety requirements specification (SRS), the cause and
effect matrix (C&E), the LOPA summary and the instrument index. No model, no network, standard library only.

  python srs_check.py                 check the files in testset/ and print the findings
  python srs_check.py --dir mydocs    check your own exports (same file names and columns)

Every finding is (sif, rule, category, message). The checks know nothing about the right answer: they only
ask whether the four documents agree with each other.
"""
import argparse
import csv
import json
import re
from pathlib import Path

HERE = Path(__file__).parent

# unit -> (dimension, factor to the base unit of that dimension)
UNITS = {"barg": ("p", 1.0), "bar(g)": ("p", 1.0), "kpa(g)": ("p", 0.01), "kpag": ("p", 0.01), "psig": ("p", 0.0689476),
         "mm": ("l", 1.0), "m": ("l", 1000.0), "degc": ("t", 1.0), "%lel": ("lel", 1.0)}
SIL_BANDS = [(10, 100, 1), (100, 1000, 2), (1000, 10000, 3)]   # RRF > low and <= high
TRIP_DIR = {"HH": "high", "H": "high", "LL": "low", "L": "low"}
ACTION = {"C": "close", "O": "open", "S": "stop"}


def load(d):
    d = Path(d)
    srs = json.loads((d / "srs.json").read_text(encoding="utf-8"))
    with open(d / "ce.csv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    ce = [r for r in rows if r["cause"]]                       # skip the effect-description row
    fixed = {"cause", "sif", "trip", "setpoint", "units", "voting", "bypass", "note"}
    effects = [c for c in rows[0].keys() if c not in fixed]
    with open(d / "lopa.csv", encoding="utf-8") as f:
        lopa = {r["sif"]: r for r in csv.DictReader(f)}
    with open(d / "instrument_index.csv", encoding="utf-8") as f:
        index = {r["tag"]: r for r in csv.DictReader(f)}
    return srs, ce, effects, lopa, index


def to_base(value, units):
    u = UNITS.get(str(units).strip().lower())
    return (u[0], float(value) * u[1]) if u else (None, None)


def same_value(v1, u1, v2, u2):
    d1, b1 = to_base(v1, u1)
    d2, b2 = to_base(v2, u2)
    if d1 is None or d1 != d2:
        return None                                            # cannot compare: units unknown or different kind
    return abs(b1 - b2) <= 1e-6 * max(1.0, abs(b1))


def required_sil(rrf):
    for lo, hi, sil in SIL_BANDS:
        if lo < rrf <= hi:
            return sil
    return None


def check(srs, ce, effects, lopa, index):
    out = []
    def flag(sif, rule, cat, msg):
        out.append(dict(sif=sif, rule=rule, category=cat, message=msg))

    srs_ids = {s["sif"] for s in srs}
    for sif_id in sorted({r["sif"] for r in ce} - srs_ids):
        tags = ", ".join(r["cause"] for r in ce if r["sif"] == sif_id)
        flag(sif_id, "R02", "not_in_srs", f"C&E trips on {tags} for {sif_id}, which is not in the SRS")

    for s in srs:
        sid = s["sif"]
        rows = [r for r in ce if r["sif"] == sid]
        if not rows:
            flag(sid, "R01", "missing_in_ce", f"{sid} is in the SRS but has no cause rows in the C&E")
        srs_tags = {i["tag"] for i in s["initiators"]}
        ce_tags = {r["cause"] for r in rows}
        if rows and srs_tags != ce_tags:
            miss, extra = sorted(srs_tags - ce_tags), sorted(ce_tags - srs_tags)
            flag(sid, "R03", "initiator", f"initiators differ: in SRS only {miss or '-'}; in C&E only {extra or '-'}")

        m = re.fullmatch(r"(\d)oo(\d)", s["voting"])
        if m and int(m.group(2)) != len(s["initiators"]):
            flag(sid, "R04", "voting", f"SRS voting {s['voting']} but {len(s['initiators'])} initiators listed")
        for r in rows:
            if r["voting"] != s["voting"]:
                flag(sid, "R04", "voting", f"{r['cause']}: C&E voting {r['voting']}, SRS {s['voting']}")
        if rows and m and len(rows) != int(m.group(2)):
            flag(sid, "R04", "voting", f"SRS voting {s['voting']} needs {m.group(2)} cause rows; the C&E has {len(rows)}")

        for i in s["initiators"]:
            for r in (r for r in rows if r["cause"] == i["tag"]):
                same = same_value(i["setpoint"], i["units"], r["setpoint"], r["units"])
                if same is False:
                    flag(sid, "R05", "setpoint", f"{i['tag']}: SRS {i['setpoint']} {i['units']}, C&E {r['setpoint']} {r['units']}")
                elif same is None:
                    flag(sid, "R05", "setpoint", f"{i['tag']}: cannot compare {i['units']} with {r['units']}")
                if TRIP_DIR.get(r["trip"]) != TRIP_DIR.get(i["trip"]):
                    flag(sid, "R06", "trip_direction", f"{i['tag']}: SRS trip {i['trip']}, C&E trip {r['trip']}")
            row = index.get(i["tag"])
            if row is None:
                flag(sid, "R09", "range", f"{i['tag']} is not in the instrument index")
            else:
                dim, sp = to_base(i["setpoint"], i["units"])
                d2, lo = to_base(row["lrv"], row["units"])
                _, hi = to_base(row["urv"], row["units"])
                if dim is None or dim != d2:
                    flag(sid, "R09", "range", f"{i['tag']}: setpoint units {i['units']} do not match index units {row['units']}")
                elif not lo <= sp <= hi:
                    flag(sid, "R09", "range", f"{i['tag']}: setpoint {i['setpoint']} {i['units']} outside calibrated range "
                                              f"{row['lrv']}-{row['urv']} {row['units']}")

        want = {f["tag"]: f["action"] for f in s["final_elements"]}
        for r in rows:
            got = {e: ACTION.get(r[e], r[e]) for e in effects if r.get(e)}
            for tag, act in want.items():
                if tag not in got:
                    flag(sid, "R07", "final_element", f"{r['cause']} does not trip {tag} in the C&E")
                elif got[tag] != act:
                    flag(sid, "R08", "action", f"{r['cause']} -> {tag}: C&E '{got[tag]}', SRS '{act}'")
            for tag in sorted(set(got) - set(want)):
                flag(sid, "R07", "final_element", f"{r['cause']} trips {tag} in the C&E; not a final element in the SRS")

        lp = lopa.get(sid)
        if lp is None:
            flag(sid, "R10", "sil", f"{sid} has no LOPA record")
        else:
            need = required_sil(float(lp["required_rrf"]))
            if need is None or s["sil"] != need:
                flag(sid, "R10", "sil", f"LOPA RRF {lp['required_rrf']} needs SIL {need}; SRS says SIL {s['sil']}")
            if float(s["response_time_s"]) > float(lp["process_safety_time_s"]):
                flag(sid, "R11", "response_time", f"SRS response time {s['response_time_s']} s exceeds the process "
                                                  f"safety time {lp['process_safety_time_s']} s")

        if "not permitted" in s["bypass"].lower():
            for r in rows:
                if r["bypass"]:
                    flag(sid, "R12", "bypass", f"{r['cause']}: C&E shows override {r['bypass']}; SRS: bypass not permitted")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(HERE / "testset"))
    a = ap.parse_args()
    findings = check(*load(a.dir))
    for f in findings:
        print(f"{f['sif']:<11} {f['rule']}  {f['message']}")
    print(f"\n{len(findings)} findings")


if __name__ == "__main__":
    main()

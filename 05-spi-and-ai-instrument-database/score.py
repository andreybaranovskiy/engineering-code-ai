"""Score the checker (part A) and every way of filling the blank cells (part B) against the answer key.

  python score.py        (no model needed: reads results/fills/)
Writes results/summary.md, results/model_cells.csv and the change files results/changes_*.csv.

Part B scores every one of the 160 blank cells of the 20 area-200 rows:
  correct        the value the sources give (numbers within 0.05 or 0.2 %, text equal ignoring case and spaces)
  wrong          a value where the sources give a different one
  invented       a value where the sources give none (the right answer is to leave the cell blank)
  missed         left blank where the sources give a value
  blank, right   left blank where the sources give none
The gate then accepts or rejects each proposed value (fill.gate): accepted values are what would reach the import.
"""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import fill
import index_check as ic

HERE = Path(__file__).parent
RES = HERE / "results"
TRUTH = json.loads((HERE / "testset" / "truth.json").read_text(encoding="utf-8"))
CELLS = TRUTH["part_b"]["cells"]
FIELDS = TRUTH["part_b"]["fields"]
BOOK_FIELDS = [f for f in FIELDS if f not in fill.PROCESS_FIELDS]


PHRASINGS = [
    ("range in psig, kPa(g) or degF, to convert (URV)",
     [(t, "urv") for t in ("200-PT-2002A", "200-PT-2002B", "200-PT-2002C", "200-TT-2003A", "200-TT-2003B",
                           "200-PT-2005A", "200-PT-2005B")]),
    ("configured range next to meter capacity (URV)", [("200-FT-2008", "urv")]),
    ("superseded range: must stay blank (LRV, URV, units)", [("200-PT-2012", f) for f in ("lrv", "urv", "units")]),
    ("'as item 15 except' (range, connection, material)",
     [("200-TT-2011", f) for f in ("lrv", "urv", "units", "process_connection", "wetted_material")]),
]


def same(field, got, want):
    if field in fill.NUMERIC:
        try:
            g = float(str(got).replace(" ", "").replace(",", ""))
        except ValueError:
            return False
        return abs(g - float(want)) <= max(0.05, 0.002 * abs(float(want)))
    return fill.flat(got) == fill.flat(want)


def verdict(field, got, want):
    if got is None:
        return "missed" if want is not None else "blank, right"
    if want is None:
        return "invented"
    return "correct" if same(field, got, want) else "wrong"


def norm(field, v):
    if field in fill.NUMERIC:
        try:
            return round(float(str(v).replace(" ", "").replace(",", "")), 3)
        except ValueError:
            return fill.flat(v)
    return fill.flat(v)


def part_a():
    rows, proc = ic.load(HERE / "testset")
    fs = [f for f in ic.check(rows, proc) if f.rule != "C00"]
    found = {d["id"] for d in TRUTH["part_a"]["defects"] for f in fs if (f.tag, f.rule) == (d["tag"], d["rule"])}
    keyed = {(d["tag"], d["rule"]) for d in TRUTH["part_a"]["defects"]}
    false = [f for f in fs if (f.tag, f.rule) not in keyed]
    traps = [t["id"] for t in TRUTH["part_a"]["traps"] for f in false if f.tag == t["tag"]]
    return len(rows), fs, found, false, traps


def load_runs():
    runs = {}
    for d in sorted((RES / "fills").glob("run*")) if (RES / "fills").exists() else []:
        props, bad, model = {}, 0, None
        for f in sorted(d.glob("*.json")):
            j = json.loads(f.read_text(encoding="utf-8"))
            model = j["model"]
            got = fill.parse(j["raw"])
            if got is None:
                bad += 1
                continue
            got = {k: v for k, v in got.items() if k in CELLS.get(f.stem, {})}
            if got:
                props[f.stem] = got
        n = len(list(d.glob("*.json")))
        if n < len(CELLS):          # an unfinished run is not scored: its missing answers would count as 'missed'
            print(f"{d.name}: {n} of {len(CELLS)} answers, not scored yet")
            continue
        runs[d.name] = {"props": props, "unparsed": bad, "files": n, "model": model}
    return runs


def evaluate(props, changes, fields):
    """Verdict for every cell, before and after the gate."""
    acc = {(c["tag"], c["field"]): c["accepted"] for c in changes}
    before, after = Counter(), Counter()
    for tag, want in CELLS.items():
        for f in fields:
            p = props.get(tag, {}).get(f)
            v = verdict(f, p["value"] if p else None, want[f])
            before[v] += 1
            if p is None:
                after[v] += 1
            elif acc[(tag, f)]:
                after[v] += 1
            else:
                after["rejected " + v] += 1
    return before, after


def consensus(runs):
    """A value proposed identically in every run; the first run's evidence is kept."""
    names = sorted(runs)
    out = {}
    for tag in CELLS:
        for f in FIELDS:
            ps = [runs[n]["props"].get(tag, {}).get(f) for n in names]
            if all(ps) and len({norm(f, p["value"]) for p in ps}) == 1:
                out.setdefault(tag, {})[f] = ps[0]
    return out


def main():
    rows, proc = ic.load(HERE / "testset")
    todo = fill.blank_rows(rows)
    texts = {r["tag"]: fill.source_text(r) for r in todo}
    L = ["# Results: article 05, checking and filling the instrument index", ""]

    n, fs, found, false, traps = part_a()
    L += ["## Part A: the checker on the export", "",
          f"{n} rows. Defects found: {len(found)} of {len(TRUTH['part_a']['defects'])}. "
          f"False findings: {len(false)}. Traps reported: {len(traps)} of {len(TRUTH['part_a']['traps'])}.", "",
          "| rule | tag | finding |", "|---|---|---|"]
    L += [f"| {f.rule} | {f.tag} | {f.msg} |" for f in sorted(fs, key=lambda f: (f.rule, f.tag))]
    missed = [d["id"] for d in TRUTH["part_a"]["defects"] if d["id"] not in found]
    L += ["", f"Missed: {', '.join(missed) or 'none'}.", ""]

    fillable = sum(v is not None for t in CELLS.values() for v in t.values())
    L += ["## Part B: filling the blank cells", "",
          f"{len(CELLS)} rows, {len(CELLS) * len(FIELDS)} blank cells, {fillable} of them fillable from the sources; "
          f"{len(CELLS) * len(FIELDS) - fillable} must stay blank.", ""]

    runs = load_runs()
    join = fill.join(rows, proc)
    ch_join = fill.gate(rows, proc, join, texts)
    fill.write_changes(RES / "changes_join.csv", ch_join)

    cols = ["correct", "wrong", "invented", "missed", "blank, right"]
    table = ["| method | cells | " + " | ".join(cols) + " | accepted correct | accepted wrong or invented | rejected correct |",
             "|---|---|" + "---|" * (len(cols) + 3)]

    def line(name, fields, props, changes):
        b, a = evaluate(props, changes, fields)
        leak = a["wrong"] + a["invented"]
        table.append(f"| {name} | {len(CELLS) * len(fields)} | " + " | ".join(str(b[c]) for c in cols) +
                     f" | {a['correct']} | {leak} | {a['rejected correct']} |")
        return b, a

    line("code: join on line or equipment", fill.PROCESS_FIELDS, join, ch_join)
    cells_rows = []
    per_field = defaultdict(Counter)
    for name, r in runs.items():
        props = r["props"]
        ch = fill.gate(rows, proc, props, texts)
        fill.write_changes(RES / f"changes_model_{name}.csv", ch)
        line(f"model, {name}: process-data fields", fill.PROCESS_FIELDS, props, ch)
        line(f"model, {name}: data-book fields", BOOK_FIELDS, props, ch)
        acc = {(c["tag"], c["field"]): c for c in ch}
        for tag, want in CELLS.items():
            for f in FIELDS:
                p = props.get(tag, {}).get(f)
                v = verdict(f, p["value"] if p else None, want[f])
                per_field[f][v] += 1
                c = acc.get((tag, f))
                cells_rows.append([name, tag, f, "" if p is None else p["value"], "" if want[f] is None else want[f],
                                   v, "" if p is None else p.get("evidence", ""),
                                   "" if c is None else ("accepted" if c["accepted"] else "rejected"),
                                   "" if c is None else "; ".join(c["reasons"])])
        # the pipeline: process fields from code, data-book fields from the model, everything through the gate
        mixed = {t: {**{f: v for f, v in props.get(t, {}).items() if f in BOOK_FIELDS}, **join.get(t, {})}
                 for t in CELLS}
        ch_mix = fill.gate(rows, proc, mixed, texts)
        fill.write_changes(RES / f"changes_pipeline_{name}.csv", ch_mix)
        line(f"pipeline, {name}: code join + model for the data book", FIELDS, mixed, ch_mix)
    if len(runs) > 1:
        cons = consensus(runs)
        ch = fill.gate(rows, proc, cons, texts)
        line(f"model, same value in all {len(runs)} runs: data-book fields", BOOK_FIELDS, cons, ch)
        mixed = {t: {**{f: v for f, v in cons.get(t, {}).items() if f in BOOK_FIELDS}, **join.get(t, {})}
                 for t in CELLS}
        ch_mix = fill.gate(rows, proc, mixed, texts)
        fill.write_changes(RES / "changes_pipeline_consensus.csv", ch_mix)
        line(f"pipeline, consensus of {len(runs)} runs", FIELDS, mixed, ch_mix)
    L += table
    if runs:
        # the quote check as first written: the whole quote, character for character
        L += ["", "### The quote check, strict against by sentence (model, all eight fields)", "",
              "| run | proposed | correct rejected: strict | correct rejected: by sentence | "
              "wrong or invented rejected: strict | wrong or invented rejected: by sentence |", "|---|---|---|---|---|---|"]
        for name, r in runs.items():
            res = {}
            for strict in (True, False):
                _, a = evaluate(r["props"], fill.gate(rows, proc, r["props"], texts, strict=strict), FIELDS)
                res[strict] = (a["rejected correct"], a["rejected wrong"] + a["rejected invented"])
            n = sum(len(v) for v in r["props"].values())
            L.append(f"| {name} | {n} | {res[True][0]} | {res[False][0]} | {res[True][1]} | {res[False][1]} |")
    if runs:
        # the data book's deliberate phrasings (testset/make_testset.py), cell by cell
        L += ["", "### The vendor's phrasings, per run (model cells that the phrasing decides)", "",
              "| phrasing | cells | " + " | ".join(f"{k}: correct or blank, right" for k in runs) + " |",
              "|---|---|" + "---|" * len(runs)]
        for label, cells in PHRASINGS:
            ok = []
            for r in runs.values():
                n = 0
                for tag, f in cells:
                    p = r["props"].get(tag, {}).get(f)
                    n += verdict(f, p["value"] if p else None, CELLS[tag][f]) in ("correct", "blank, right")
                ok.append(str(n))
            L.append(f"| {label} | {len(cells)} | " + " | ".join(ok) + " |")
    if runs:
        r0 = next(iter(runs.values()))
        L += ["", f"Model: {r0['model']}, local, through Ollama. Answers per run: " +
              ", ".join(f"{k} {v['files']} ({v['unparsed']} unparsable)" for k, v in runs.items()) + ".", "",
              "### Model verdicts per field, all runs together", "",
              "| field | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
        L += [f"| {f} | " + " | ".join(str(per_field[f][c]) for c in cols) + " |" for f in FIELDS]
        with open(RES / "model_cells.csv", "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["run", "tag", "field", "proposed", "truth", "verdict", "evidence", "gate", "reasons"])
            w.writerows(cells_rows)
    L += ["", "Every model cell, with its evidence and the gate's decision: `results/model_cells.csv`.", ""]
    (RES / "summary.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()

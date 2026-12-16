"""Propose values for the blank cells of the index export, then gate every proposal before it may be imported.

  python fill.py join                      fill fluid and design conditions from the process data, in code
  python fill.py prompts                   write the model prompts to results/prompts/
  python fill.py live --runs 3             ask a local Ollama model (default qwen2.5:7b) to fill every blank cell
                                           from the process data and the vendor data book; answers go to
                                           results/fills/run<N>/<tag>.json

Nothing here writes to the index. A proposal is a row of a change file (tag, field, value, evidence), and it is
accepted only if (1) its evidence is a quote that really is in the source text and (2) the index with the value
applied passes index_check.py on that field. The change file is what an engineer reviews and then loads into
the design tool with the tool's own import.
Set OLLAMA_URL (default http://localhost:11434) to use another host.
"""
import argparse
import csv
import io
import json
import os
import re
import urllib.request
from pathlib import Path

import index_check as ic

HERE = Path(__file__).parent
TS = HERE / "testset"
RES = HERE / "results"
FIELDS = ["fluid", "design_pressure_barg", "design_temp_degC", "lrv", "urv", "units", "process_connection",
          "wetted_material"]
PROCESS_FIELDS = FIELDS[:3]
NUMERIC = {"design_pressure_barg", "design_temp_degC", "lrv", "urv"}
UNITS = sorted(set().union(*ic.UNITS_OF.values()))

SYSTEM = f"""You fill blank fields in an instrument index from two sources: the process data table (line list and
equipment list) and an extract from the vendor data book. For each blank field give the value and an exact quote
from the source that supports it. If the sources do not state the value, give null. Do not guess.
- fluid, design_pressure_barg, design_temp_degC: from the process data row for the instrument's line or equipment.
- lrv, urv, units: the calibrated range. units must be one of: {", ".join(UNITS)}. Convert if the source uses
  other units: 1 psi = 0.0689476 bar, 1 kPa = 0.01 bar, degC = (degF - 32) / 1.8.
- process_connection must be one of: {", ".join(sorted(ic.CONNECTIONS))}.
- wetted_material must be one of: {", ".join(sorted(ic.MATERIALS))}.
Reply with JSON only: {{"tag": "...", "fields": {{"<field>": {{"value": ..., "evidence": "..."}}}}}}"""

TAGREF = re.compile(r"\b(\d{3}-[A-Z]{2,4}-\d{4})([A-Z](?:/[A-Z])*)?\b")


def tags_in(text):
    """Tags named in a paragraph, with the vendor's group notation expanded: 200-PT-2005A/B -> A and B."""
    out = set()
    for base, sfx in TAGREF.findall(text):
        out |= {base + s for s in sfx.split("/")} if sfx else {base}
    return out


def paragraphs():
    return [p.strip() for p in (TS / "databook.txt").read_text(encoding="utf-8").split("\n\n") if p.strip()]


def retrieve(tag):
    """The data-book paragraphs that name the tag, then any paragraph they refer to ('as item 15 (200-TT-2009)').
    The same text goes to the model and to the evidence check."""
    paras = paragraphs()
    own = [p for p in paras if tag in tags_in(p)]
    refs = set().union(*(tags_in(p) for p in own)) - {tag} if own else set()
    more = [p for p in paras if p not in own and tags_in(p) & refs and not tags_in(p) & {tag}]
    return own, more


def proc_text():
    return (TS / "process_data.csv").read_text(encoding="utf-8")


def blanks(r):
    """The fields this row needs and does not have (the same definition as rule C00)."""
    need = ic.REQUIRED + (["lrv", "urv", "units"] if ic.code(r["tag"]) in ic.RANGED else [])
    return [f for f in FIELDS if f in need and not str(r[f]).strip()]


def blank_rows(rows):
    return [r for r in rows if blanks(r)]


def join(rows, proc):
    """Fluid and design conditions from the process data, by line or equipment id (spaces and hyphens ignored)."""
    out = {}
    for r in blank_rows(rows):
        p = proc.get(ic.key(r["line_or_equipment"])) if r["line_or_equipment"].strip() else None
        for f in PROCESS_FIELDS:
            if f in blanks(r) and p:
                out.setdefault(r["tag"], {})[f] = {"value": p[f], "evidence": f"process_data.csv: {p['id']}"}
    return out


def prompt(r):
    own, more = retrieve(r["tag"])
    blank = blanks(r)
    ident = {k: r[k] for k in ("tag", "instrument_type", "service", "line_or_equipment")}
    book = "\n\n".join(own) if own else "(no paragraph names this tag)"
    if more:
        book += "\n\nReferred to above:\n" + "\n\n".join(more)
    return (f"Instrument:\n{json.dumps(ident)}\n\nBlank fields: {', '.join(blank)}\n\n"
            f"Process data:\n{proc_text()}\nVendor data book:\n{book}")


def source_text(r):
    own, more = retrieve(r["tag"])
    return proc_text() + "\n" + "\n".join(own + more)


def call(model, user):
    base = os.environ.get("OLLAMA_URL", "http://localhost:11434")
    body = json.dumps({"model": model, "stream": False, "format": "json", "options": {"num_ctx": 8192},
                       "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}).encode()
    req = urllib.request.Request(base + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        return json.load(resp)["message"]["content"]


def parse(raw):
    """The model's answer as {field: {value, evidence}}; values that say 'null' or are empty become None."""
    m = re.search(r"\{.*\}", raw, re.S)
    try:
        d = json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None
    if not isinstance(d, dict):
        return None
    fs = d.get("fields", d)
    out = {}
    for f in FIELDS:
        v = fs.get(f) if isinstance(fs, dict) else None
        if isinstance(v, dict):
            val, ev = v.get("value"), v.get("evidence")
        else:
            val, ev = v, None
        if val is None or str(val).strip().lower() in ("", "null", "none", "n/a"):
            continue
        out[f] = {"value": val, "evidence": ev or ""}
    return out


def flat(s):
    return " ".join(str(s).split()).lower()


def quote_ok(ev, text, strict=False):
    """strict: the whole quote is in the source, character for character (whitespace and case aside).
    Otherwise: a leading label such as 'Vendor data book:' is dropped, and the quote is split into sentences
    (and at '...'); every piece must be in the source. A quote stitched from two real sentences passes;
    a sentence that is not in the source does not."""
    ev, text = flat(ev), flat(text)
    if not ev:
        return False
    if ev in text or strict:
        return ev in text
    body = re.sub(r"^[a-z_ ]{3,30}:\s*", "", ev)
    pieces = [x.strip(" .,;\"'") for x in re.split(r"(?<=\.)\s+|\.\.\.|…", body)]
    pieces = [x for x in pieces if len(x) >= 3]
    return bool(pieces) and all(x in text for x in pieces)


def gate(rows, proc, proposals, texts, strict=False):
    """Decide every proposal. proposals: {tag: {field: {value, evidence}}}; texts: {tag: source text}.
    Returns a list of change rows with accepted True/False and the reasons."""
    changes = []
    trial = [dict(r) for r in rows]
    by = {r["tag"]: r for r in trial}
    for tag, fs in proposals.items():
        for f, p in fs.items():
            reasons = []
            ev = str(p.get("evidence") or "")
            if not ev.startswith("process_data.csv: ") and not quote_ok(ev, texts[tag], strict):
                reasons.append("evidence not found in the source")
            v = p["value"]
            if f in NUMERIC:
                try:
                    v = float(str(v).replace(" ", "").replace(",", ""))
                except ValueError:
                    reasons.append("not a number")
            changes.append({"tag": tag, "field": f, "value": v, "evidence": ev, "reasons": reasons})
            if not reasons:
                by[tag][f] = f"{v:g}" if isinstance(v, float) else str(v)
    found = [x for x in ic.check(trial, proc) if x.rule != "C00"]
    for c in changes:
        for x in found:
            if x.tag == c["tag"] and c["field"] in x.fields:
                c["reasons"].append(f"{x.rule}: {x.msg}")
        c["accepted"] = not c["reasons"]
    return changes


def write_changes(path, changes):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["tag", "field", "proposed_value", "evidence", "accepted", "reasons"])
        for c in changes:
            v = c["value"]
            w.writerow([c["tag"], c["field"], f"{v:g}" if isinstance(v, float) else v, c["evidence"],
                        "yes" if c["accepted"] else "no", "; ".join(c["reasons"])])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["join", "prompts", "live"])
    ap.add_argument("--model", default="qwen2.5:7b")
    ap.add_argument("--runs", type=int, default=3)
    a = ap.parse_args()
    rows, proc = ic.load(TS)
    todo = blank_rows(rows)
    if a.mode == "join":
        props = join(rows, proc)
        ch = gate(rows, proc, props, {r["tag"]: source_text(r) for r in todo})
        write_changes(RES / "changes_join.csv", ch)
        print(f"{len(ch)} proposals, {sum(c['accepted'] for c in ch)} accepted -> results/changes_join.csv")
        return
    if a.mode == "prompts":
        d = RES / "prompts"
        d.mkdir(parents=True, exist_ok=True)
        (d / "system.txt").write_text(SYSTEM, encoding="utf-8")
        for r in todo:
            (d / f"{r['tag']}.txt").write_text(prompt(r), encoding="utf-8")
        print(f"{len(todo)} prompts -> results/prompts/")
        return
    for run in range(1, a.runs + 1):
        d = RES / "fills" / f"run{run}"
        d.mkdir(parents=True, exist_ok=True)
        for r in todo:
            f = d / f"{r['tag']}.json"
            if f.exists():
                continue
            raw = call(a.model, prompt(r))
            f.write_text(json.dumps({"model": a.model, "raw": raw}, indent=1), encoding="utf-8")
            print(run, r["tag"], raw[:100].replace("\n", " "), flush=True)


if __name__ == "__main__":
    main()

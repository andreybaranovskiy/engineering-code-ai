"""Score the deterministic checker and the saved model reviews against the answer key.

  python score.py       (no model needed: reads results/reviews/)
Writes results/summary.md and results/llm_findings.csv.

A defect counts as found when a finding names the same SIF and one of the defect's categories.
A finding that matches no defect is 'not in the key'. Each one is listed so a person can judge it.

Matching on SIF and category is generous: it credits a finding on the right SIF even when the explanation is
wrong. So every model finding was also judged by hand (results/adjudication.csv): right (the defect, for the
right reason), wrong_reason (the right SIF and roughly the right field, but an explanation that is wrong),
false (not a defect; false:sil_band = the SIL band misapplied), or trap (flags one of the two traps).
The second table uses those verdicts.
"""
import csv
import json
import re
from pathlib import Path

import srs_check as sc

HERE = Path(__file__).parent
RES = HERE / "results"
TRUTH = json.loads((HERE / "testset" / "truth.json").read_text(encoding="utf-8"))
DEFECTS, TRAPS = TRUTH["defects"], TRUTH["traps"]


def matches(f, d):
    return f.get("sif") == d["sif"] and f.get("category") in d["cat"]


def parse(raw):
    m = re.search(r"\{.*\}", raw, re.S)
    try:
        return json.loads(m.group(0)).get("findings", []) if m else None
    except json.JSONDecodeError:
        return None


def score(findings):
    found = {d["id"] for d in DEFECTS for f in findings if matches(f, d)}
    stray = [f for f in findings if not any(matches(f, d) for d in DEFECTS)]
    return found, stray


def main():
    lines = []
    chk = sc.check(*sc.load(HERE / "testset"))
    c_found, c_stray = score(chk)
    runs = sorted((RES / "reviews").glob("run*")) if (RES / "reviews").exists() else []
    llm = {}
    rows = []
    for rd in runs:
        fs, bad = [], 0
        for f in sorted(rd.glob("*.json")):
            got = parse(json.loads(f.read_text(encoding="utf-8"))["raw"])
            if got is None:
                bad += 1
                continue
            for g in got:
                g = {k: str(v) for k, v in g.items()} if isinstance(g, dict) else {"issue": str(g)}
                g.setdefault("sif", f.stem if f.stem.startswith("SIF") else "")
                fs.append(g)
                hit = [d["id"] for d in DEFECTS if matches(g, d)]
                rows.append(dict(run=rd.name, prompt=f.stem, sif=g.get("sif", ""), category=g.get("category", ""),
                                 matches=" ".join(hit) or "-", issue=g.get("issue", "")))
        llm[rd.name] = (fs, bad)

    def kinds(found, kind):
        return sum(1 for d in DEFECTS if d["kind"] == kind and d["id"] in found)
    n_rule = sum(d["kind"] == "rule" for d in DEFECTS)
    n_sem = sum(d["kind"] == "semantic" for d in DEFECTS)
    lines += ["| Reviewer | Rule-type defects found | Semantic defects found | Findings | Findings not in the key |",
              "|---|---|---|---|---|",
              f"| Deterministic checker | {kinds(c_found, 'rule')}/{n_rule} | {kinds(c_found, 'semantic')}/{n_sem} | {len(chk)} | {len(c_stray)} |"]
    per_run = {}
    for name, (fs, bad) in llm.items():
        found, stray = score(fs)
        per_run[name] = found
        lines.append(f"| qwen2.5:7b, {name} | {kinds(found, 'rule')}/{n_rule} | {kinds(found, 'semantic')}/{n_sem} | "
                     f"{len(fs)} | {len(stray)} |" + (f" ({bad} unreadable answers)" if bad else ""))
    if per_run:
        every = set.intersection(*per_run.values())
        anyr = set.union(*per_run.values())
        lines += ["", f"Found by the model in every run: {', '.join(sorted(every)) or 'none'}",
                  f"Found by the model in at least one run: {', '.join(sorted(anyr)) or 'none'}",
                  f"Checker + model (any run): {len(c_found | anyr)}/{len(DEFECTS)}"]
    lines += ["", "Per defect (C = checker, 1-3 = model runs):", ""]
    for d in DEFECTS:
        marks = ("C" if d["id"] in c_found else "-") + "".join(n[-1] if d["id"] in f else "-" for n, f in per_run.items())
        lines.append(f"- {d['id']} [{marks}] {d['kind']:<8} {d['sif']}: {d['what']}")
    lines += ["", "Traps (not defects): did anyone report them?", ""]
    for t in TRAPS:
        hits = [r for r in rows if r["sif"] == t["sif"] and r["matches"] == "-"]
        lines.append(f"- {t['sif']}: {t['what']} -> model findings on this SIF not in the key: {len(hits)}")
    RES.mkdir(exist_ok=True)
    with open(RES / "llm_findings.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["run", "prompt", "sif", "category", "matches", "issue"])
        w.writeheader()
        w.writerows(rows)
    adj = RES / "adjudication.csv"
    if adj.exists():
        with open(adj, encoding="utf-8") as fh:
            av = list(csv.DictReader(fh))
        lines += ["", "Judged by hand (results/adjudication.csv):", "",
                  "| Reviewer | Defects found for the right reason | Right SIF, wrong reason | False findings | of which SIL band misapplied | Traps reported |",
                  "|---|---|---|---|---|---|",
                  f"| Deterministic checker | {len(c_found)}/{len(DEFECTS)} | 0 | {len(c_stray)} | 0 | 0 |"]
        allright = []
        for run in sorted({r["run"] for r in av}):
            rs = [r for r in av if r["run"] == run]
            right = sorted({r["verdict"].split(":")[1] for r in rs if r["verdict"].startswith("right")})
            allright.append(set(right))
            lines.append(f"| qwen2.5:7b, {run} | {len(right)}/{len(DEFECTS)} ({', '.join(right)}) | "
                         f"{sum(r['verdict'].startswith('wrong_reason') for r in rs)} | "
                         f"{sum(r['verdict'].startswith('false') for r in rs)} | "
                         f"{sum(r['verdict'] == 'false:sil_band' for r in rs)} | {sum(r['verdict'] == 'trap' for r in rs)} |")
        if allright:
            lines += ["", f"Right for the right reason in every run: {', '.join(sorted(set.intersection(*allright))) or 'none'}; "
                          f"in at least one run: {', '.join(sorted(set.union(*allright))) or 'none'}"]
    text = "\n".join(lines)
    (RES / "summary.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

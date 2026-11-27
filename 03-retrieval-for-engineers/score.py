"""Score the saved answers against the answer key, and report what the citation checker caught.

  python score.py        (no model or API key needed: it reads results/answers/)
Writes results/summary.md and results/answers.csv.

Answer classes, from the regexes in corpus/questions.json:
  right       the current value, and not the superseded one (or the superseded one only as history)
  stale       the superseded or unamended value
  wrong       neither
  not-stated  the answer says the documents do not answer it
"""
import csv
import json
import re
from collections import Counter
from pathlib import Path

import cite_check as cc
import eval_retrieval as ev

HERE = Path(__file__).parent
RES = HERE / "results"
HISTORY = re.compile(r"amend|supersed|replac|instead|updated|previous|earlier|rejected|not acceptable|not permitted|from \d+", re.I)


def classify(q, text):
    if cc.NOT_STATED.search(text) and not (q["right"] and re.search(q["right"], text, re.I)):
        return "not-stated"
    if not q["right"]:
        return "wrong"
    r = re.search(q["right"], text, re.I) is not None
    t = bool(q["trap"]) and re.search(q["trap"], text, re.I) is not None
    if r and (not t or HISTORY.search(text)):
        return "right"
    if t:
        return "stale"
    return "wrong"


def cite_ok(q, ans, lib):
    cites = ans.get("citations") or [] if ans else []
    if not q["source"]:
        return not cites
    keys = {(cc.clean_id(c.get("doc")), cc.clean_id(c.get("rev")), cc.clean_id(c.get("clause"))) for c in cites}
    return any((d, lib.register.current_rev(d), cl) in keys for d, cl in q["source"])


def main():
    lib = cc.Library()
    rows = []
    for cfg in ("A", "B"):
        for q in ev.QUESTIONS:
            f = RES / "answers" / cfg / f"{q['id']}.json"
            if not f.exists():
                continue
            saved = json.loads(f.read_text(encoding="utf-8"))
            ans = cc.parse(saved["raw"])
            text = str(ans.get("answer", "")) if ans else saved["raw"]
            cls = classify(q, text)
            good = cls == "right" or (cls == "not-stated" and not q["source"])
            flags = cc.check(ans, lib)
            rows.append({"config": cfg, "qid": q["id"], "kind": q["kind"], "question": q["q"],
                         "answer": text, "expected": q["answer"], "class": cls, "correct": good,
                         "cites_current_source": cite_ok(q, ans, lib),
                         "flags": " | ".join(f"{c} {m}" for c, m in flags),
                         "citations": json.dumps((ans or {}).get("citations", []), ensure_ascii=False)})
    with open(RES / "answers.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    out = ["| Config | Answers | Correct | Stale value | Other wrong | Wrongly 'not stated' | Cites the current clause | Wrong and flagged | Wrong and silent | Correct but flagged |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for cfg in ("A", "B"):
        rs = [r for r in rows if r["config"] == cfg]
        if not rs:
            continue
        wrong = [r for r in rs if not r["correct"]]
        out.append("| {} | {} | {} | {} | {} | {} | {} | {} | {} | {} |".format(
            cfg, len(rs), sum(r["correct"] for r in rs),
            sum(r["class"] == "stale" for r in rs),
            sum(r["class"] == "wrong" for r in rs),
            sum(r["class"] == "not-stated" and not r["correct"] for r in rs),
            sum(r["cites_current_source"] for r in rs),
            sum(bool(r["flags"]) for r in wrong), sum(not r["flags"] for r in wrong),
            sum(bool(r["flags"]) for r in rs if r["correct"])))
    codes = Counter((r["config"], f.split()[0]) for r in rows for f in r["flags"].split(" | ") if f)
    out += ["", "Flags raised, by check:", ""]
    out += [f"- {cfg} {code}: {n}" for (cfg, code), n in sorted(codes.items())]
    out += ["", "Every answer that is wrong, or flagged:", ""]
    for r in rows:
        if not r["correct"] or r["flags"]:
            out.append(f"- **{r['config']} {r['qid']}** ({r['class']}) {r['question']} -> {r['answer']!r}"
                       f"{'  FLAGS: ' + r['flags'] if r['flags'] else '  (no flag)'}")
    text = "\n".join(out)
    (RES / "summary.md").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()

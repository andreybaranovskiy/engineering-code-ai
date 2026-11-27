"""Measure retrieval on the 28 answerable questions, one change at a time.

  python eval_retrieval.py            prints the table and writes results/retrieval.md
A hit is the clause that answers the question, in the revision the register says is current.
'Stale first' counts questions where a superseded revision or an uncontrolled copy of that same
clause is ranked above the current one (or is in the top 5 and the current one is not).
"""
import json
from pathlib import Path

import kb

HERE = Path(__file__).parent
QUESTIONS = json.loads((kb.CORPUS / "questions.json").read_text(encoding="utf-8"))

CONFIGS = [
    ("R1", "Fixed 400-character windows, BM25", dict(chunking="windows", method="bm25", glossary=False, register=False)),
    ("R2", "Clause chunks with their address (title, clause no.), BM25", dict(chunking="clauses", method="bm25", glossary=False, register=False)),
    ("R3", "+ character n-grams, fused (RRF)", dict(chunking="clauses", method="hybrid", glossary=False, register=False)),
    ("R4", "+ project glossary, clause numbers looked up", dict(chunking="clauses", method="hybrid", glossary=True, register=False)),
    ("R5", "+ document register (current revisions, TQ amendments)", dict(chunking="clauses", method="hybrid", glossary=True, register=True)),
]


def make(cfg):
    reg = kb.Register()
    chunks = kb.build(cfg["chunking"], reg if cfg["register"] else None)
    if not cfg["register"]:
        for c in chunks:
            c.status = reg.status(c)
    return kb.Retriever(chunks, cfg["method"], kb.load_glossary() if cfg["glossary"] else None,
                        lookup=cfg["glossary"]), reg


def clause_spans():
    """(file, clause) -> (start, end) of the clause body, for scoring window chunks."""
    spans = {}
    for p in kb.corpus_files():
        for c in kb.chunk_clauses(p):
            spans[(c.file, c.clause)] = (c.start, c.end)
    return spans


SPANS = clause_spans()


def matches(chunk, doc, clause):
    """Does this chunk carry (doc, clause)? Clause chunks by id; windows by >= 50 % overlap with the clause."""
    if chunk.doc != doc:
        return False
    if chunk.clause:
        return chunk.clause == clause
    span = SPANS.get((chunk.file, clause))
    if not span:
        return False
    a, b = max(span[0], chunk.start), min(span[1], chunk.end)
    return (b - a) >= 0.5 * (span[1] - span[0])


def judge(hits, q):
    good = lambda c: c.status in ("Current", "Approved", "Rejected") and any(matches(c, d, cl) for d, cl in q["source"])
    stale = lambda c: c.status in ("Superseded", "Uncontrolled") and any(matches(c, d, cl) for d, cl in q["source"])
    first_good = next((i for i, c in enumerate(hits) if good(c)), None)
    first_stale = next((i for i, c in enumerate(hits) if stale(c)), None)
    stale_first = first_stale is not None and (first_good is None or first_stale < first_good)
    return {
        "hit1": first_good == 0,
        "hit5": first_good is not None,
        "stale_first": stale_first,
        # ...and the stale text actually says something different from the current revision
        "stale_differs": stale_first and norm(hits[first_stale]) not in CURRENT_TEXT,
    }


def norm(c):
    return " ".join(c.text.split()) if c.clause else None


CURRENT_TEXT = {" ".join(c.text.split()) for c in kb.build("clauses", kb.Register())}


def run():
    rows, detail = [], {}
    answerable = [q for q in QUESTIONS if q["source"]]
    for name, desc, cfg in CONFIGS:
        r, _ = make(cfg)
        res = {q["id"]: judge(r.search(q["q"], 5), q) for q in answerable}
        detail[name] = res
        n = len(res)
        rows.append((name, desc, sum(v["hit1"] for v in res.values()), sum(v["hit5"] for v in res.values()),
                     sum(v["stale_first"] for v in res.values()), sum(v["stale_differs"] for v in res.values()), n))
    return rows, detail


def main():
    rows, detail = run()
    lines = ["| Config | What changes | Right clause first | Right clause in top 5 | Stale copy ranked above it | ...and it says something different |",
             "|---|---|---|---|---|---|"]
    for name, desc, h1, h5, st, sd, n in rows:
        differs = "n/a" if name == "R1" else f"{sd}/{n}"   # windows carry no clause to compare
        lines.append(f"| {name} | {desc} | {h1}/{n} | {h5}/{n} | {st}/{n} | {differs} |")
    out = "\n".join(lines)
    print(out)
    misses = {name: [qid for qid, v in d.items() if not v["hit1"] or v["stale_first"]] for name, d in detail.items()}
    print("\nmissed or stale-first:", json.dumps(misses, indent=1))
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "retrieval.md").write_text(out + "\n\nRight clause not first, or a stale copy above it, per config:\n\n" +
        "\n".join(f"- {k}: {', '.join(v) or 'none'}" for k, v in misses.items()) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
